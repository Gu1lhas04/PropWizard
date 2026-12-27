"""Análises de minutos/rotação de um jogador a partir dos gamelogs da BD."""
from datetime import datetime

from sqlalchemy import func as sa_func
from sqlalchemy import or_
from sqlalchemy.orm import Session

from models import Game, Player, PlayerGameLog
from services.errors import ServiceError
from services.positions import position_of
from services.season import current_season_dates

MIN_DOMINO_GAMES = 3   # jogos mínimos COM e SEM a estrela para comparar


def _team_abbr(team_name: str | None) -> str | None:
    from nba_api.stats.static import teams as nba_teams_static
    if not team_name:
        return None
    name = team_name.lower()
    for t in nba_teams_static.get_teams():
        if t["full_name"].lower() == name:
            return t["abbreviation"]
    return None


def _avg_stats(logs) -> dict:
    n = len(logs)
    if n == 0:
        return {"pts": 0, "ast": 0, "reb": 0, "fga": 0, "min": 0}
    return {
        "pts": round(sum(lg.pts or 0 for lg in logs) / n, 1),
        "ast": round(sum(lg.ast or 0 for lg in logs) / n, 1),
        "reb": round(sum(lg.reb or 0 for lg in logs) / n, 1),
        "fga": round(sum(lg.fga or 0 for lg in logs) / n, 1),
        "min": round(sum(lg.min or 0 for lg in logs) / n, 1),
    }


def domino_effect(db: Session, player_id: int) -> dict:
    """
    Domino Effect: when a star player is OUT, how do teammates' stats change?
    Compares teammate averages WITH vs WITHOUT the star player.

    Só conta jogos da equipa atual da estrela, na época atual, a partir do
    primeiro jogo dela nessa equipa (antes disso ela não estava "fora", não
    estava lá). Um colega só conta nos jogos em que jogou PELA equipa (não
    contra), e precisa de MIN_DOMINO_GAMES jogos com e sem a estrela.
    """
    star = db.query(Player).filter(Player.id == player_id).first()
    if not star:
        raise ServiceError("Player not found", 404)
    if not star.team_id:
        raise ServiceError("Player has no team", 400)

    star_info = {"id": star.id, "name": star.name, "image": star.image, "position": position_of(star)}
    empty = {"star_player": star_info, "sample_size": {"games_with": 0, "games_without": 0}, "teammates": []}

    # Jogos terminados da equipa nesta época
    season_start, _ = current_season_dates()
    team_games = (
        db.query(Game)
        .filter(
            or_(Game.home_team_id == star.team_id, Game.visitor_team_id == star.team_id),
            Game.status == "Final",
            Game.game_date >= season_start,
        )
        .all()
    )
    game_dates = {g.nba_game_id: g.game_date for g in team_games if g.nba_game_id}
    team_abbr = _team_abbr(star.team.name if star.team else None)

    def played_for_team(log) -> bool:
        # num jogo da equipa, quem tem o adversário = a própria equipa jogou do outro lado
        return log.game_id in game_dates and (team_abbr is None or log.opponent_team_abbr != team_abbr)

    star_game_ids = {
        lg.game_id for lg in db.query(PlayerGameLog).filter(PlayerGameLog.player_id == player_id).all()
        if played_for_team(lg)
    }
    if not star_game_ids:
        return empty

    # Antes do primeiro jogo da estrela nesta equipa ela não estava "fora"
    def _naive(d):
        return d.replace(tzinfo=None) if d is not None and d.tzinfo else d
    first_with_team = min(_naive(game_dates[g]) for g in star_game_ids)
    eligible = {gid for gid, d in game_dates.items() if _naive(d) >= first_with_team}
    games_without_star = eligible - star_game_ids

    teammates = (
        db.query(Player)
        .filter(Player.team_id == star.team_id, Player.id != player_id)
        .all()
    )

    results = []
    for tm in teammates:
        # um registo por jogo, só jogos em que jogou PELA equipa
        subq = (
            db.query(sa_func.min(PlayerGameLog.id).label("min_id"))
            .filter(PlayerGameLog.player_id == tm.id)
            .group_by(PlayerGameLog.game_id)
            .subquery()
        )
        tm_logs = [
            lg for lg in db.query(PlayerGameLog).filter(PlayerGameLog.id == subq.c.min_id).all()
            if lg.game_id in eligible and played_for_team(lg)
        ]
        logs_with = [lg for lg in tm_logs if lg.game_id in star_game_ids]
        logs_without = [lg for lg in tm_logs if lg.game_id in games_without_star]

        if len(logs_with) < MIN_DOMINO_GAMES or len(logs_without) < MIN_DOMINO_GAMES:
            continue

        with_stats = _avg_stats(logs_with)
        without_stats = _avg_stats(logs_without)
        delta, delta_pct = {}, {}
        for key in ["pts", "ast", "reb", "fga", "min"]:
            d = round(without_stats[key] - with_stats[key], 1)
            delta[key] = d
            delta_pct[key] = round((d / with_stats[key]) * 100, 1) if with_stats[key] else 0

        results.append({
            "id": tm.id,
            "name": tm.name,
            "image": tm.image,
            "position": position_of(tm),
            "is_next_man_up": False,
            "with_star": with_stats,
            "without_star": without_stats,
            "delta": delta,
            "delta_pct": delta_pct,
            "games_with": len(logs_with),
            "games_without": len(logs_without),
        })

    # Mais minutos ganhos primeiro, depois pontos
    results.sort(key=lambda x: (x["delta"]["min"], x["delta"]["pts"]), reverse=True)

    # "Next Man Up": mesma posição com mais minutos ganhos; senão, quem ganha mais minutos
    candidates = [r for r in results if r["delta"]["min"] > 0]
    star_position = position_of(star)
    same_position = [r for r in candidates if star_position and r["position"] == star_position]
    if same_position or candidates:
        (same_position or candidates)[0]["is_next_man_up"] = True

    return {
        "star_player": star_info,
        "sample_size": {"games_with": len(star_game_ids), "games_without": len(games_without_star)},
        "teammates": results,
    }


def rotation_predictor(db: Session, player_id: int) -> dict:
    """
    Predict minutes for the player's next game based on recent trends.
    Uses weighted average of last 5, last 10, and season averages.
    """
    player = db.query(Player).filter(Player.id == player_id).first()
    if not player:
        raise ServiceError("Player not found", 404)

    # Get deduplicated gamelogs with minutes, ordered by date desc
    subq = (
        db.query(sa_func.min(PlayerGameLog.id).label("min_id"))
        .filter(
            PlayerGameLog.player_id == player_id,
            PlayerGameLog.min.isnot(None),
            PlayerGameLog.min > 0,
        )
        .group_by(PlayerGameLog.game_id)
        .subquery()
    )
    logs = (
        db.query(PlayerGameLog)
        .filter(PlayerGameLog.id == subq.c.min_id)
        .order_by(PlayerGameLog.game_date.desc())
        .all()
    )

    if len(logs) < 3:
        raise ServiceError("Not enough game data", 404)

    last_5 = logs[:5]
    last_10 = logs[:10]
    all_logs = logs

    avg_5 = round(sum(lg.min for lg in last_5) / len(last_5), 1)
    avg_10 = round(sum(lg.min for lg in last_10) / len(last_10), 1)
    season_avg = round(sum(lg.min for lg in all_logs) / len(all_logs), 1)

    # Trend: compare last 5 vs last 10
    if len(last_10) >= 6:
        older_5 = last_10[5:]
        avg_older = sum(lg.min for lg in older_5) / len(older_5)
        diff = avg_5 - avg_older
        if diff > 1.5:
            trend = "up"
        elif diff < -1.5:
            trend = "down"
        else:
            trend = "stable"
    else:
        trend = "stable"

    # Next game opponent
    next_opponent = None
    vs_opponent_avg = None
    vs_opponent_games = 0

    if player.team_id:
        today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        ng = (
            db.query(Game)
            .filter(
                or_(Game.home_team_id == player.team_id, Game.visitor_team_id == player.team_id),
                Game.game_date >= today,
            )
            .order_by(Game.game_date.asc())
            .first()
        )
        if ng:
            is_home = ng.home_team_id == player.team_id
            opp_team = ng.visitor_team if is_home else ng.home_team
            if opp_team:
                next_opponent = opp_team.name
                # Find logs vs this opponent
                opp_logs = [
                    lg for lg in all_logs
                    if lg.opponent_team_abbr and opp_team.name and
                    lg.opponent_team_abbr.upper()[:3] in opp_team.name.upper()
                ]
                if opp_logs:
                    vs_opponent_avg = round(sum(lg.min for lg in opp_logs) / len(opp_logs), 1)
                    vs_opponent_games = len(opp_logs)

    # Weighted prediction: 50% last 5, 30% last 10, 20% season (+ opponent bonus)
    predicted = round(avg_5 * 0.5 + avg_10 * 0.3 + season_avg * 0.2, 1)
    if vs_opponent_avg is not None and vs_opponent_games >= 2:
        # Blend in opponent data (15% weight, taken from others proportionally)
        predicted = round(predicted * 0.85 + vs_opponent_avg * 0.15, 1)

    return {
        "player_id": player.id,
        "player_name": player.name,
        "predicted_min": predicted,
        "trend": trend,
        "last_5_avg": avg_5,
        "last_10_avg": avg_10,
        "season_avg": season_avg,
        "vs_opponent_avg": vs_opponent_avg,
        "vs_opponent_games": vs_opponent_games,
        "next_opponent": next_opponent,
    }


def blowout_bench(db: Session, player_id: int) -> dict:
    """
    Analyze if a player loses minutes in blowout games (margin >= 15)
    and who benefits from extra playing time.
    """
    BLOWOUT_MARGIN = 15

    player = db.query(Player).filter(Player.id == player_id).first()
    if not player:
        raise ServiceError("Player not found", 404)

    # Get deduplicated gamelogs with game_id
    subq = (
        db.query(sa_func.min(PlayerGameLog.id).label("min_id"))
        .filter(
            PlayerGameLog.player_id == player_id,
            PlayerGameLog.min.isnot(None),
            PlayerGameLog.min > 0,
        )
        .group_by(PlayerGameLog.game_id)
        .subquery()
    )
    player_logs = (
        db.query(PlayerGameLog)
        .filter(PlayerGameLog.id == subq.c.min_id)
        .all()
    )

    if len(player_logs) < 5:
        raise ServiceError("Not enough game data", 404)

    # Build a map of game_id -> margin from the Game model
    game_ids = [lg.game_id for lg in player_logs if lg.game_id]
    games = db.query(Game).filter(Game.nba_game_id.in_(game_ids)).all()
    game_margin_map = {}
    for g in games:
        if g.home_score is not None and g.visitor_score is not None:
            game_margin_map[g.nba_game_id] = abs(g.home_score - g.visitor_score)

    normal_mins = []
    blowout_mins = []
    normal_game_ids = set()
    blowout_game_ids = set()

    for log in player_logs:
        margin = game_margin_map.get(log.game_id)
        if margin is None:
            continue
        if margin >= BLOWOUT_MARGIN:
            blowout_mins.append(log.min)
            blowout_game_ids.add(log.game_id)
        else:
            normal_mins.append(log.min)
            normal_game_ids.add(log.game_id)

    if not blowout_mins or not normal_mins:
        return {
            "player_id": player.id,
            "player_name": player.name,
            "normal_games": {"count": len(normal_mins), "avg_min": round(sum(normal_mins) / max(len(normal_mins), 1), 1)},
            "blowout_games": {"count": len(blowout_mins), "avg_min": round(sum(blowout_mins) / max(len(blowout_mins), 1), 1) if blowout_mins else 0},
            "min_delta": 0,
            "risk_label": "BAIXO",
            "bench_beneficiaries": [],
        }

    avg_normal = round(sum(normal_mins) / len(normal_mins), 1)
    avg_blowout = round(sum(blowout_mins) / len(blowout_mins), 1)
    delta = round(avg_blowout - avg_normal, 1)

    if delta <= -5:
        risk_label = "ALTO"
    elif delta <= -2:
        risk_label = "MÉDIO"
    else:
        risk_label = "BAIXO"

    # Find bench beneficiaries (teammates who gain minutes in blowouts)
    # Only consider games the player actually played — this ensures teammates
    # are compared on the same games (same team context)
    all_player_game_ids = normal_game_ids | blowout_game_ids
    beneficiaries = []
    if player.team_id and blowout_game_ids:
        teammates = (
            db.query(Player)
            .filter(Player.team_id == player.team_id, Player.id != player_id)
            .all()
        )
        for tm in teammates:
            tm_subq = (
                db.query(sa_func.min(PlayerGameLog.id).label("min_id"))
                .filter(
                    PlayerGameLog.player_id == tm.id,
                    PlayerGameLog.min.isnot(None),
                    PlayerGameLog.min > 0,
                )
                .group_by(PlayerGameLog.game_id)
                .subquery()
            )
            tm_logs = (
                db.query(PlayerGameLog)
                .filter(PlayerGameLog.id == tm_subq.c.min_id)
                .all()
            )

            # Only keep logs from games the player also played (same team context)
            tm_logs = [lg for lg in tm_logs if lg.game_id in all_player_game_ids]

            tm_normal = [lg.min for lg in tm_logs if lg.game_id in normal_game_ids]
            tm_blowout = [lg.min for lg in tm_logs if lg.game_id in blowout_game_ids]

            if len(tm_blowout) < 2 or len(tm_normal) < 2:
                continue

            tm_avg_normal = round(sum(tm_normal) / len(tm_normal), 1)
            tm_avg_blowout = round(sum(tm_blowout) / len(tm_blowout), 1)
            tm_delta = round(tm_avg_blowout - tm_avg_normal, 1)

            if tm_delta > 0:
                beneficiaries.append({
                    "id": tm.id,
                    "name": tm.name,
                    "image": tm.image,
                    "normal_min": tm_avg_normal,
                    "blowout_min": tm_avg_blowout,
                    "delta": tm_delta,
                })

        beneficiaries.sort(key=lambda x: x["delta"], reverse=True)
        beneficiaries = beneficiaries[:5]  # Top 5

    return {
        "player_id": player.id,
        "player_name": player.name,
        "normal_games": {"count": len(normal_mins), "avg_min": avg_normal},
        "blowout_games": {"count": len(blowout_mins), "avg_min": avg_blowout},
        "min_delta": delta,
        "risk_label": risk_label,
        "bench_beneficiaries": beneficiaries,
    }
