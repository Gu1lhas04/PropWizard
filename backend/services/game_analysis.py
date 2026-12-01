"""Análises pré-jogo calculadas a partir da BD (sem chamadas externas)."""
from sqlalchemy import or_
from sqlalchemy.orm import Session

from models import Game, Player, PlayerGameLog, PlayerProp
from services.markets import STAT_MAP


def head_to_head(db: Session, game: Game) -> dict:
    """Registo entre as duas equipas do jogo, a partir dos jogos terminados na BD."""

    home_id = game.home_team_id
    visitor_id = game.visitor_team_id

    # Find all Final games between these two teams (either direction)
    h2h_games = (
        db.query(Game)
        .filter(
            Game.status == "Final",
            Game.home_score.isnot(None),
            Game.visitor_score.isnot(None),
            (
                (Game.home_team_id == home_id) & (Game.visitor_team_id == visitor_id)
            ) | (
                (Game.home_team_id == visitor_id) & (Game.visitor_team_id == home_id)
            ),
        )
        .order_by(Game.game_date.desc())
        .all()
    )

    home_wins = 0
    visitor_wins = 0
    home_total_score = 0
    visitor_total_score = 0

    recent_games = []
    for g in h2h_games:
        # Determine scores from perspective of the requested game's teams
        if g.home_team_id == home_id:
            h_score = g.home_score
            v_score = g.visitor_score
        else:
            h_score = g.visitor_score
            v_score = g.home_score

        home_total_score += h_score
        visitor_total_score += v_score

        if h_score > v_score:
            home_wins += 1
        else:
            visitor_wins += 1

        recent_games.append({
            "game_date": g.game_date,
            "home_team": g.home_team.name if g.home_team else "Unknown",
            "home_score": g.home_score,
            "visitor_team": g.visitor_team.name if g.visitor_team else "Unknown",
            "visitor_score": g.visitor_score,
        })

    games_played = len(h2h_games)

    return {
        "home_team": {
            "id": home_id,
            "name": game.home_team.name if game.home_team else "Unknown",
            "image": game.home_team.image if game.home_team else None,
            "wins": home_wins,
            "avg_score": round(home_total_score / games_played, 1) if games_played else 0,
        },
        "visitor_team": {
            "id": visitor_id,
            "name": game.visitor_team.name if game.visitor_team else "Unknown",
            "image": game.visitor_team.image if game.visitor_team else None,
            "wins": visitor_wins,
            "avg_score": round(visitor_total_score / games_played, 1) if games_played else 0,
        },
        "games_played": games_played,
        "recent_games": recent_games[:10],
    }


def top_props(db: Session, game: Game, lookback: int = 10) -> list:
    """Melhores props dos jogadores das duas equipas, ordenadas por hit rate."""

    team_ids = [game.home_team_id, game.visitor_team_id]

    # Get all players from both teams
    team_players = (
        db.query(Player)
        .filter(Player.team_id.in_(team_ids))
        .all()
    )
    player_map_by_id = {p.id: p for p in team_players}
    player_map_by_name = {p.name.lower(): p for p in team_players}
    player_ids = list(player_map_by_id.keys())
    player_names = [p.name for p in team_players]

    # Query props by player_id OR player_name to catch unmatched props
    props = (
        db.query(PlayerProp)
        .filter(
            or_(
                PlayerProp.player_id.in_(player_ids),
                PlayerProp.player_name.in_(player_names),
            )
        )
        .all()
    )

    # Deduplicate: track seen (player_name, market_key) combos
    seen = set()
    results = []
    for prop in props:
        if prop.market_key not in STAT_MAP:
            continue

        dedup_key = (prop.player_name.lower(), prop.market_key)
        if dedup_key in seen:
            continue
        seen.add(dedup_key)

        # Resolve player: prefer by id, fallback to name match
        player = None
        if prop.player_id and prop.player_id in player_map_by_id:
            player = player_map_by_id[prop.player_id]
        else:
            player = player_map_by_name.get(prop.player_name.lower())

        if not player:
            continue

        stat_info = STAT_MAP[prop.market_key]
        stat_key = stat_info["key"]

        logs_query = (
            db.query(PlayerGameLog)
            .filter(PlayerGameLog.player_id == player.id)
            .order_by(PlayerGameLog.game_date.desc())
        )
        if lookback > 0:
            logs_query = logs_query.limit(lookback)

        game_logs = logs_query.all()
        total_stat = 0
        hits = 0
        for log in game_logs:
            stat_value = getattr(log, stat_key, None)
            if stat_value is not None:
                total_stat += stat_value
                if stat_value >= prop.line:
                    hits += 1

        total_games = len(game_logs)
        if total_games == 0:
            continue

        hit_rate = hits / total_games
        player_avg = total_stat / total_games

        results.append({
            "player_id": player.id,
            "player_name": player.name,
            "player_image": player.image,
            "team_name": player.team.name if player.team else "Unknown",
            "team_image": player.team.image if player.team else None,
            "stat_label": stat_info["label"],
            "market_key": prop.market_key,
            "line": prop.line,
            "hit_rate": round(hit_rate, 3),
            "hits": hits,
            "total_games": total_games,
            "player_avg": round(player_avg, 1),
            "over_odds": prop.over_odds,
            "under_odds": prop.under_odds,
        })

    # desempate fixo (sem ele a ordem dos empates depende da base de dados)
    results.sort(key=lambda x: (-x["hit_rate"], x["player_id"], x["market_key"]))
    return results[:20]


def blowout_risk(db: Session, game: Game) -> dict:
    """
    Calculate blowout risk using a multi-factor algorithm:
    - Factor 1: Win % gap (30%)
    - Factor 2: Blowout rate directional (25%)
    - Factor 3: Net PPG gap (20%)
    - Factor 4: Home advantage (10%)
    - Factor 5: Recent form (15%)
    """

    BLOWOUT_MARGIN = 15

    def _get_finished_games(team_id: int):
        """Get all finished games for a team, split into home and away."""
        home_games = (
            db.query(Game)
            .filter(
                Game.home_team_id == team_id,
                Game.status == "Final",
                Game.home_score.isnot(None),
                Game.visitor_score.isnot(None),
            )
            .all()
        )
        away_games = (
            db.query(Game)
            .filter(
                Game.visitor_team_id == team_id,
                Game.status == "Final",
                Game.home_score.isnot(None),
                Game.visitor_score.isnot(None),
            )
            .all()
        )
        return home_games, away_games

    def _team_stats(team_id: int):
        """Compute comprehensive stats for a team from finished games."""
        home_games, away_games = _get_finished_games(team_id)

        total_scored = 0
        total_allowed = 0
        total_games = 0
        wins = 0
        blowout_wins = 0
        blowout_losses = 0
        home_margins = []
        away_margins = []
        all_margins = []

        for g in home_games:
            margin = g.home_score - g.visitor_score  # positive = team won at home
            home_margins.append(margin)
            all_margins.append(margin)
            total_scored += g.home_score
            total_allowed += g.visitor_score
            total_games += 1
            if margin > 0:
                wins += 1
                if margin >= BLOWOUT_MARGIN:
                    blowout_wins += 1
            elif margin <= -BLOWOUT_MARGIN:
                blowout_losses += 1

        for g in away_games:
            margin = g.visitor_score - g.home_score  # positive = team won away
            away_margins.append(margin)
            all_margins.append(margin)
            total_scored += g.visitor_score
            total_allowed += g.home_score
            total_games += 1
            if margin > 0:
                wins += 1
                if margin >= BLOWOUT_MARGIN:
                    blowout_wins += 1
            elif margin <= -BLOWOUT_MARGIN:
                blowout_losses += 1

        if total_games == 0:
            return {
                "win_pct": 0.0, "ppg": 0.0, "oppg": 0.0, "net_ppg": 0.0,
                "blowout_win_pct": 0.0, "blowout_loss_pct": 0.0,
                "home_margin_avg": 0.0, "away_margin_avg": 0.0,
                "avg_margin": 0.0, "sample_size": 0,
                "last10_win_pct": 0.0,
            }

        ppg = total_scored / total_games
        oppg = total_allowed / total_games

        # Recent form: last 10 games by date
        all_games_sorted = sorted(
            [(g, g.home_score - g.visitor_score) for g in home_games]
            + [(g, g.visitor_score - g.home_score) for g in away_games],
            key=lambda x: x[0].game_date,
            reverse=True,
        )
        last10 = all_games_sorted[:10]
        last10_wins = sum(1 for _, m in last10 if m > 0)
        last10_pct = last10_wins / len(last10) if last10 else 0.0

        return {
            "win_pct": round(wins / total_games, 3),
            "ppg": round(ppg, 1),
            "oppg": round(oppg, 1),
            "net_ppg": round(ppg - oppg, 1),
            "blowout_win_pct": round((blowout_wins / total_games) * 100, 1),
            "blowout_loss_pct": round((blowout_losses / total_games) * 100, 1),
            "home_margin_avg": round(sum(home_margins) / len(home_margins), 1) if home_margins else 0.0,
            "away_margin_avg": round(sum(away_margins) / len(away_margins), 1) if away_margins else 0.0,
            "avg_margin": round(sum(abs(m) for m in all_margins) / total_games, 1),
            "sample_size": total_games,
            "last10_win_pct": round(last10_pct, 2),
        }

    home_stats = _team_stats(game.home_team_id)
    visitor_stats = _team_stats(game.visitor_team_id)
    total_sample = home_stats["sample_size"] + visitor_stats["sample_size"]

    # Determine favorite/underdog by win_pct
    if home_stats["win_pct"] >= visitor_stats["win_pct"]:
        fav_stats, dog_stats = home_stats, visitor_stats
    else:
        fav_stats, dog_stats = visitor_stats, home_stats

    # --- Factor 1: Win % gap (weight 30%) ---
    win_pct_gap = abs(home_stats["win_pct"] - visitor_stats["win_pct"])
    factor1_score = min(win_pct_gap / 0.40 * 100, 100)

    # --- Factor 2: Blowout rate directional (weight 25%) ---
    fav_blowout_win = fav_stats["blowout_win_pct"]
    dog_blowout_loss = dog_stats["blowout_loss_pct"]
    factor2_score = (fav_blowout_win + dog_blowout_loss) / 2

    # --- Factor 3: Net PPG gap (weight 20%) ---
    net_gap = abs(home_stats["net_ppg"] - visitor_stats["net_ppg"])
    factor3_score = min(net_gap / 15 * 100, 100)

    # --- Factor 4: Home advantage (weight 10%) ---
    home_margin_at_home = home_stats["home_margin_avg"]
    visitor_margin_away = visitor_stats["away_margin_avg"]
    # If home team wins at home (positive) and visitor loses away (negative), both contribute
    home_adv_raw = max(home_margin_at_home, 0) + abs(min(visitor_margin_away, 0))
    factor4_score = min(home_adv_raw / 20 * 100, 100)

    # --- Factor 5: Recent form (weight 15%) ---
    form_gap = abs(home_stats["last10_win_pct"] - visitor_stats["last10_win_pct"])
    factor5_score = min(form_gap / 0.60 * 100, 100)

    # --- Final blowout risk score ---
    blowout_risk = (
        factor1_score * 0.30
        + factor2_score * 0.25
        + factor3_score * 0.20
        + factor4_score * 0.10
        + factor5_score * 0.15
    )
    blowout_risk = round(min(max(blowout_risk, 0), 100), 1)

    if blowout_risk >= 65:
        risk_label = "ALTO"
    elif blowout_risk >= 40:
        risk_label = "MÉDIO"
    else:
        risk_label = "BAIXO"

    # Average absolute margin across both teams
    avg_margin = round(
        (home_stats["avg_margin"] * home_stats["sample_size"]
         + visitor_stats["avg_margin"] * visitor_stats["sample_size"])
        / max(total_sample, 1),
        1,
    )

    return {
        "game_id": game.id,
        "home_team": {
            "id": game.home_team_id,
            "name": game.home_team.name if game.home_team else "Unknown",
            "image": game.home_team.image if game.home_team else None,
        },
        "visitor_team": {
            "id": game.visitor_team_id,
            "name": game.visitor_team.name if game.visitor_team else "Unknown",
            "image": game.visitor_team.image if game.visitor_team else None,
        },
        "blowout_risk_pct": blowout_risk,
        "risk_label": risk_label,
        "factors": {
            "win_pct_gap": {
                "score": round(factor1_score, 1),
                "home_win_pct": home_stats["win_pct"],
                "visitor_win_pct": visitor_stats["win_pct"],
            },
            "blowout_history": {
                "score": round(factor2_score, 1),
                "fav_blowout_win_pct": fav_blowout_win,
                "dog_blowout_loss_pct": dog_blowout_loss,
            },
            "net_ppg_gap": {
                "score": round(factor3_score, 1),
                "home_net_ppg": home_stats["net_ppg"],
                "visitor_net_ppg": visitor_stats["net_ppg"],
            },
            "home_advantage": {
                "score": round(factor4_score, 1),
                "home_margin_home": home_stats["home_margin_avg"],
                "visitor_margin_away": visitor_stats["away_margin_avg"],
            },
            "recent_form": {
                "score": round(factor5_score, 1),
                "home_last10_pct": home_stats["last10_win_pct"],
                "visitor_last10_pct": visitor_stats["last10_win_pct"],
            },
        },
        "avg_margin": avg_margin,
        "sample_size": total_sample,
    }
