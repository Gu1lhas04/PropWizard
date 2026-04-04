from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session
from sqlalchemy import or_, func as sa_func
from typing import Optional
from datetime import datetime
from database import get_db, SessionLocal
from models import Player, PlayerProp, PlayerGameLog, Game, Team
from services.nba_stats import NBAStatsService
from services.tracking_stats import TrackingStatsService
from dependencies import get_current_user
import time

from cache import cache_get, cache_set

router = APIRouter(prefix="/stats", tags=["stats"])

# Conjunto de player_ids com background task já em curso — evita tasks duplicados
_fetching_in_progress: set[int] = set()

SHOT_ZONE_CACHE_TTL = 6 * 3600  # 6 hours
DEF_ZONE_CACHE_TTL = 6 * 3600


def _update_gamelog_background(player_id: int):
    """Runs update_player_gamelog in a background task with its own DB session.
    Ignora se já houver um task em curso para este jogador.
    """
    if player_id in _fetching_in_progress:
        return
    _fetching_in_progress.add(player_id)
    db = SessionLocal()
    try:
        NBAStatsService(db).update_player_gamelog(player_id)
    finally:
        db.close()
        _fetching_in_progress.discard(player_id)


@router.get("/player/{player_id}/history")
def get_player_history(
    player_id: int,
    background_tasks: BackgroundTasks,
    limit: int = Query(10, ge=1, le=82),
    opponent: Optional[str] = Query(None),
    without_teammate_ids: Optional[list[int]] = Query(None),
    with_teammate_ids: Optional[list[int]] = Query(None),
    db: Session = Depends(get_db),
    request: Request = None,
):
    player = db.query(Player).filter(Player.id == player_id).first()
    if not player:
        raise HTTPException(status_code=404, detail="Player not found")

    # Filtro de colegas é premium — verificar se o utilizador tem acesso
    if (without_teammate_ids or with_teammate_ids):
        try:
            user = get_current_user(request, db)
            if user.subscription_tier != "premium":
                raise HTTPException(status_code=403, detail="O filtro por colegas requer plano Premium")
        except HTTPException as e:
            if e.status_code == 403:
                raise
            raise HTTPException(status_code=401, detail="Autenticação necessária para usar filtros avançados")

    service = NBAStatsService(db)

    # Sempre dispara update em background — nunca bloqueia o request
    background_tasks.add_task(_update_gamelog_background, player_id)

    has_logs = db.query(PlayerGameLog).filter(PlayerGameLog.player_id == player_id).first()

    # Retorna histórico com filtros
    history = service.get_player_history(
        player_id,
        limit=limit,
        opponent=opponent,
        without_teammate_ids=without_teammate_ids,
        with_teammate_ids=with_teammate_ids,
    )

    # Lista de equipas adversárias (para o filtro no frontend)
    all_opponents = (
        db.query(PlayerGameLog.opponent_team_abbr)
        .filter(
            PlayerGameLog.player_id == player_id,
            PlayerGameLog.opponent_team_abbr.isnot(None),
        )
        .distinct()
        .all()
    )
    opponents = sorted([r[0] for r in all_opponents])

    # Get current prop lines for this player (by player_id or player_name)
    props = db.query(PlayerProp).filter(
        (PlayerProp.player_id == player_id) | (PlayerProp.player_name == player.name)
    ).all()

    # Converter para dicionário por mercado
    prop_lines = {}
    for prop in props:
        prop_lines[prop.market_key] = {
            "line": prop.line,
            "over_odds": prop.over_odds,
            "under_odds": prop.under_odds
        }

    # Next game info
    next_game_data = None
    if player.team_id:
        now = datetime.now()
        ng = db.query(Game).filter(
            or_(Game.home_team_id == player.team_id, Game.visitor_team_id == player.team_id),
            Game.game_date > now,
            ~Game.status.ilike("%final%"),
        ).order_by(Game.game_date.asc()).first()
        if ng:
            is_home = ng.home_team_id == player.team_id
            opp = ng.visitor_team if is_home else ng.home_team
            # Resolve NBA abbreviation via static list (no API call)
            opp_abbr = None
            if opp:
                from nba_api.stats.static import teams as _nba_teams_static
                for t in _nba_teams_static.get_teams():
                    if (t["full_name"].lower() == opp.name.lower()
                            or t["nickname"].lower() in opp.name.lower()):
                        opp_abbr = t["abbreviation"]
                        break
            next_game_data = {
                "opponent_team": opp.name if opp else None,
                "opponent_team_id": opp.id if opp else None,
                "opponent_abbr": opp_abbr,
                "opponent_image": opp.image if opp else None,
                "game_date": ng.game_date.strftime("%Y-%m-%d") if ng.game_date else None,
                "game_id": ng.nba_game_id or str(ng.id),
                "is_home": is_home,
            }

    # Fetch Tracking Stats com timeout de 1s — não bloqueia se a NBA API estiver lenta
    import concurrent.futures
    tracking_stats = {}
    executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)
    try:
        future = executor.submit(TrackingStatsService().get_player_tracking_stats, player_id)
        tracking_stats = future.result(timeout=1)
    except Exception:
        future.cancel()
    finally:
        executor.shutdown(wait=False)

    return {
        "player_name": player.name,
        "history": history,
        "prop_lines": prop_lines,
        "opponents": opponents,
        "next_game": next_game_data,
        "tracking_stats": tracking_stats,
        "fetching": not has_logs,
    }


@router.get("/player/{player_id}/domino-effect")
def get_domino_effect(
    player_id: int,
    db: Session = Depends(get_db),
):
    """
    Domino Effect: when a star player is OUT, how do teammates' stats change?
    Compares teammate averages WITH vs WITHOUT the star player.
    """
    star = db.query(Player).filter(Player.id == player_id).first()
    if not star:
        raise HTTPException(status_code=404, detail="Player not found")

    if not star.team_id:
        raise HTTPException(status_code=400, detail="Player has no team")

    # All game_ids where the star played (deduplicated)
    star_game_ids_q = (
        db.query(PlayerGameLog.game_id)
        .filter(PlayerGameLog.player_id == player_id)
        .distinct()
    )
    star_game_ids = {r[0] for r in star_game_ids_q.all()}

    if not star_game_ids:
        return {
            "star_player": {
                "id": star.id, "name": star.name,
                "image": star.image, "position": star.position,
            },
            "sample_size": {"games_with": 0, "games_without": 0},
            "teammates": [],
        }

    # All games the team played this season (home or visitor)
    team_games_q = (
        db.query(Game.nba_game_id)
        .filter(
            or_(Game.home_team_id == star.team_id, Game.visitor_team_id == star.team_id),
            Game.status == "Final",
        )
    )
    team_game_ids = {r[0] for r in team_games_q.all() if r[0]}

    # Get all teammates on the same team (excluding the star)
    teammates = (
        db.query(Player)
        .filter(Player.team_id == star.team_id, Player.id != player_id)
        .all()
    )

    results = []
    max_games_without = 0

    for tm in teammates:
        # All deduplicated logs for this teammate
        subq = (
            db.query(sa_func.min(PlayerGameLog.id).label("min_id"))
            .filter(PlayerGameLog.player_id == tm.id)
            .group_by(PlayerGameLog.game_id)
            .subquery()
        )
        tm_logs = (
            db.query(PlayerGameLog)
            .filter(PlayerGameLog.id == subq.c.min_id)
            .all()
        )

        # Only keep logs from games the team played (filters out games from previous teams)
        tm_logs = [l for l in tm_logs if l.game_id in team_game_ids]

        logs_with = [l for l in tm_logs if l.game_id in star_game_ids]
        logs_without = [l for l in tm_logs if l.game_id not in star_game_ids]

        # Minimum sample size
        if len(logs_without) < 3:
            continue

        def avg_stats(logs):
            n = len(logs)
            if n == 0:
                return {"pts": 0, "ast": 0, "reb": 0, "fga": 0, "min": 0}
            return {
                "pts": round(sum(l.pts or 0 for l in logs) / n, 1),
                "ast": round(sum(l.ast or 0 for l in logs) / n, 1),
                "reb": round(sum(l.reb or 0 for l in logs) / n, 1),
                "fga": round(sum(l.fga or 0 for l in logs) / n, 1),
                "min": round(sum(l.min or 0 for l in logs) / n, 1),
            }

        with_stats = avg_stats(logs_with)
        without_stats = avg_stats(logs_without)

        delta = {}
        delta_pct = {}
        for key in ["pts", "ast", "reb", "fga", "min"]:
            d = round(without_stats[key] - with_stats[key], 1)
            delta[key] = d
            delta_pct[key] = round((d / with_stats[key]) * 100, 1) if with_stats[key] else 0

        if len(logs_without) > max_games_without:
            max_games_without = len(logs_without)

        results.append({
            "id": tm.id,
            "name": tm.name,
            "image": tm.image,
            "position": tm.position,
            "is_next_man_up": False,
            "with_star": with_stats,
            "without_star": without_stats,
            "delta": delta,
            "delta_pct": delta_pct,
            "games_with": len(logs_with),
            "games_without": len(logs_without),
        })

    # Sort by minutes gained descending (primary), then pts delta (secondary)
    results.sort(key=lambda x: (x["delta"]["min"], x["delta"]["pts"]), reverse=True)

    # Mark "Next Man Up": same position + biggest minutes increase
    if star.position:
        for r in results:
            if r["position"] and r["position"] == star.position and r["delta"]["min"] > 0:
                r["is_next_man_up"] = True
                break
    # Fallback: if no same-position match, pick whoever gains most minutes
    if not any(r["is_next_man_up"] for r in results):
        for r in results:
            if r["delta"]["min"] > 0:
                r["is_next_man_up"] = True
                break

    return {
        "star_player": {
            "id": star.id,
            "name": star.name,
            "image": star.image,
            "position": star.position,
        },
        "sample_size": {
            "games_with": len(star_game_ids),
            "games_without": max_games_without,
        },
        "teammates": results,
    }


@router.get("/player/{player_id}/rotation-predictor")
def get_rotation_predictor(
    player_id: int,
    db: Session = Depends(get_db),
):
    """
    Predict minutes for the player's next game based on recent trends.
    Uses weighted average of last 5, last 10, and season averages.
    """
    player = db.query(Player).filter(Player.id == player_id).first()
    if not player:
        raise HTTPException(status_code=404, detail="Player not found")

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
        raise HTTPException(status_code=404, detail="Not enough game data")

    last_5 = logs[:5]
    last_10 = logs[:10]
    all_logs = logs

    avg_5 = round(sum(l.min for l in last_5) / len(last_5), 1)
    avg_10 = round(sum(l.min for l in last_10) / len(last_10), 1)
    season_avg = round(sum(l.min for l in all_logs) / len(all_logs), 1)

    # Trend: compare last 5 vs last 10
    if len(last_10) >= 6:
        older_5 = last_10[5:]
        avg_older = sum(l.min for l in older_5) / len(older_5)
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
                    l for l in all_logs
                    if l.opponent_team_abbr and opp_team.name and
                    l.opponent_team_abbr.upper()[:3] in opp_team.name.upper()
                ]
                if opp_logs:
                    vs_opponent_avg = round(sum(l.min for l in opp_logs) / len(opp_logs), 1)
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


@router.get("/player/{player_id}/blowout-bench")
def get_blowout_bench(
    player_id: int,
    db: Session = Depends(get_db),
):
    """
    Analyze if a player loses minutes in blowout games (margin >= 15)
    and who benefits from extra playing time.
    """
    BLOWOUT_MARGIN = 15

    player = db.query(Player).filter(Player.id == player_id).first()
    if not player:
        raise HTTPException(status_code=404, detail="Player not found")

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
        raise HTTPException(status_code=404, detail="Not enough game data")

    # Build a map of game_id -> margin from the Game model
    game_ids = [l.game_id for l in player_logs if l.game_id]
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
            tm_logs = [l for l in tm_logs if l.game_id in all_player_game_ids]

            tm_normal = [l.min for l in tm_logs if l.game_id in normal_game_ids]
            tm_blowout = [l.min for l in tm_logs if l.game_id in blowout_game_ids]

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


@router.get("/player/{player_id}/shot-zones")
def get_shot_zones(player_id: int, db: Session = Depends(get_db)):
    """
    Returns shot zone breakdown for a player (current season).
    Uses NBA ShotChartDetail API and caches results for 6 hours.
    """
    player = db.query(Player).filter(Player.id == player_id).first()
    if not player:
        raise HTTPException(status_code=404, detail="Player not found")

    cached = cache_get(f"shot_zones:{player_id}")
    if cached:
        return cached

    import logging
    import pandas as _pd
    logger = logging.getLogger(__name__)

    # stats.nba.com is protected by Cloudflare and checks TLS fingerprint.
    # curl_cffi impersonates Chrome's TLS handshake, bypassing the block.
    try:
        from curl_cffi import requests as _cffi_requests
    except ImportError:
        import requests as _cffi_requests  # fallback (likely to fail)

    url = "https://stats.nba.com/stats/shotchartdetail"
    params = {
        "PlayerID": player_id,
        "TeamID": 0,
        "Season": "2025-26",
        "SeasonType": "Regular Season",
        "ContextMeasure": "FGA",
        "LeagueID": "00",
        "Month": 0,
        "OpponentTeamID": 0,
        "Period": 0,
        "LastNGamesNullable": 0,
        "RangeType": 0,
        "StartRange": 0,
        "EndRange": 0,
    }
    headers = {
        "Referer": "https://www.nba.com/",
        "Origin": "https://www.nba.com",
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "en-US,en;q=0.9",
        "x-nba-stats-origin": "stats",
        "x-nba-stats-token": "true",
    }

    try:
        resp = _cffi_requests.get(
            url, params=params, headers=headers,
            impersonate="chrome110", timeout=20,
        )
        resp.raise_for_status()
        data = resp.json()
        headers_row = data["resultSets"][0]["headers"]
        rows = data["resultSets"][0]["rowSet"]
        shots_df = _pd.DataFrame(rows, columns=headers_row)
    except Exception as e:
        logger.warning(f"ShotChartDetail error for player {player_id}: {e}")
        raise HTTPException(status_code=503, detail=f"NBA API error: {e}")

    if shots_df.empty:
        result = {"player_id": player_id, "zones": []}
        cache_set(f"shot_zones:{player_id}", result, SHOT_ZONE_CACHE_TTL)
        return result

    ZONE_ORDER = [
        "Restricted Area",
        "In The Paint (Non-RA)",
        "Mid-Range",
        "Left Corner 3",
        "Right Corner 3",
        "Left Above Break 3",
        "Right Above Break 3",
    ]

    zones: dict[str, dict] = {}
    for _, row in shots_df.iterrows():
        zone = str(row.get("SHOT_ZONE_BASIC", "Unknown"))
        made = int(row.get("SHOT_MADE_FLAG", 0))
        shot_type = str(row.get("SHOT_TYPE", "2PT Field Goal"))
        pts_value = 3 if "3PT" in shot_type else 2

        # Split "Above the Break 3" into left/right using LOC_X
        # NBA coords: LOC_X < 0 = left side, LOC_X >= 0 = right side
        if zone == "Above the Break 3":
            loc_x = row.get("LOC_X", 0)
            zone = "Left Above Break 3" if (loc_x is not None and float(loc_x) < 0) else "Right Above Break 3"

        if zone not in zones:
            zones[zone] = {"attempts": 0, "made": 0, "points": 0}
        zones[zone]["attempts"] += 1
        zones[zone]["made"] += made
        zones[zone]["points"] += made * pts_value

    zone_list = []
    for zone_name in ZONE_ORDER:
        if zone_name in zones:
            z = zones[zone_name]
            fg_pct = round(z["made"] / z["attempts"], 3) if z["attempts"] > 0 else 0
            zone_list.append({
                "zone": zone_name,
                "attempts": z["attempts"],
                "made": z["made"],
                "points": z["points"],
                "fg_pct": fg_pct,
            })

    # Include any zones not in ZONE_ORDER
    for zone_name, z in zones.items():
        if zone_name not in ZONE_ORDER:
            fg_pct = round(z["made"] / z["attempts"], 3) if z["attempts"] > 0 else 0
            zone_list.append({
                "zone": zone_name,
                "attempts": z["attempts"],
                "made": z["made"],
                "points": z["points"],
                "fg_pct": fg_pct,
            })

    result = {"player_id": player_id, "zones": zone_list}
    cache_set(f"shot_zones:{player_id}", result, SHOT_ZONE_CACHE_TTL)
    return result


def _aggregate_zones(shots_df) -> list[dict]:
    """Shared zone aggregation logic for shot chart dataframes."""
    import pandas as _pd
    ZONE_ORDER = [
        "Restricted Area", "In The Paint (Non-RA)", "Mid-Range",
        "Left Corner 3", "Right Corner 3", "Left Above Break 3", "Right Above Break 3",
    ]
    zones: dict[str, dict] = {}
    for _, row in shots_df.iterrows():
        zone = str(row.get("SHOT_ZONE_BASIC", "Unknown"))
        made = int(row.get("SHOT_MADE_FLAG", 0))
        shot_type = str(row.get("SHOT_TYPE", "2PT Field Goal"))
        pts_value = 3 if "3PT" in shot_type else 2
        if zone == "Above the Break 3":
            loc_x = row.get("LOC_X", 0)
            zone = "Left Above Break 3" if (loc_x is not None and float(loc_x) < 0) else "Right Above Break 3"
        if zone not in zones:
            zones[zone] = {"attempts": 0, "made": 0, "points": 0}
        zones[zone]["attempts"] += 1
        zones[zone]["made"] += made
        zones[zone]["points"] += made * pts_value

    zone_list = []
    for zone_name in ZONE_ORDER:
        if zone_name in zones:
            z = zones[zone_name]
            fg_pct = round(z["made"] / z["attempts"], 3) if z["attempts"] > 0 else 0
            zone_list.append({"zone": zone_name, "attempts": z["attempts"],
                               "made": z["made"], "points": z["points"], "fg_pct": fg_pct})
    return zone_list


@router.get("/player/{player_id}/opponent-defensive-zones")
def get_opponent_defensive_zones(player_id: int, db: Session = Depends(get_db)):
    """
    Returns shot zones where the player's next opponent allows the most points.
    Uses ShotChartDetail with OpponentTeamID to get all shots taken against that team.
    """
    import logging
    import pandas as _pd
    logger = logging.getLogger(__name__)

    player = db.query(Player).filter(Player.id == player_id).first()
    if not player or not player.team_id:
        raise HTTPException(status_code=404, detail="Player or team not found")

    # Find next game opponent
    now = datetime.now()
    ng = db.query(Game).filter(
        or_(Game.home_team_id == player.team_id, Game.visitor_team_id == player.team_id),
        Game.game_date >= now,
        ~Game.status.ilike("%final%"),
    ).order_by(Game.game_date.asc()).first()

    if not ng:
        raise HTTPException(status_code=404, detail="No upcoming game found")

    is_home = ng.home_team_id == player.team_id
    opp_team = ng.visitor_team if is_home else ng.home_team
    if not opp_team:
        raise HTTPException(status_code=404, detail="Opponent team not found")

    # Map our DB team name to NBA team ID via nba_api static list
    from nba_api.stats.static import teams as nba_teams_static
    all_nba_teams = nba_teams_static.get_teams()

    opp_name_lower = opp_team.name.lower()
    nba_team_id = None
    for t in all_nba_teams:
        if (t["full_name"].lower() == opp_name_lower
                or t["nickname"].lower() in opp_name_lower
                or t["abbreviation"].lower() in opp_name_lower):
            nba_team_id = t["id"]
            break

    if not nba_team_id:
        raise HTTPException(status_code=404, detail=f"Could not map team '{opp_team.name}' to NBA ID")

    cached = cache_get(f"def_zones:{nba_team_id}")
    if cached:
        return cached

    try:
        from curl_cffi import requests as _cffi_requests
    except ImportError:
        import requests as _cffi_requests

    url = "https://stats.nba.com/stats/shotchartdetail"
    params = {
        "PlayerID": 0,
        "TeamID": 0,
        "OpponentTeamID": nba_team_id,
        "Season": "2025-26",
        "SeasonType": "Regular Season",
        "ContextMeasure": "FGA",
        "LeagueID": "00",
        "Month": 0,
        "Period": 0,
        "LastNGamesNullable": 0,
        "RangeType": 0,
        "StartRange": 0,
        "EndRange": 0,
    }
    headers = {
        "Referer": "https://www.nba.com/",
        "Origin": "https://www.nba.com",
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "en-US,en;q=0.9",
        "x-nba-stats-origin": "stats",
        "x-nba-stats-token": "true",
    }

    try:
        resp = _cffi_requests.get(url, params=params, headers=headers,
                                   impersonate="chrome110", timeout=20)
        resp.raise_for_status()
        data = resp.json()
        headers_row = data["resultSets"][0]["headers"]
        rows = data["resultSets"][0]["rowSet"]
        shots_df = _pd.DataFrame(rows, columns=headers_row)
    except Exception as e:
        logger.warning(f"Defensive zones error for team {opp_team.name}: {e}")
        raise HTTPException(status_code=503, detail=f"NBA API error: {e}")

    if shots_df.empty:
        result = {"team_id": nba_team_id, "team_name": opp_team.name, "zones": []}
        cache_set(f"def_zones:{nba_team_id}", result, DEF_ZONE_CACHE_TTL)
        return result

    zone_list = _aggregate_zones(shots_df)
    result = {"team_id": nba_team_id, "team_name": opp_team.name, "zones": zone_list}
    cache_set(f"def_zones:{nba_team_id}", result, DEF_ZONE_CACHE_TTL)
    return result
