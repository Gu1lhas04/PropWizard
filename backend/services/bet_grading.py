"""Avaliação de apostas pendentes (corre no worker e no POST /bets/grade)."""
import logging
from datetime import datetime

from sqlalchemy.orm import Session

from database import SessionLocal
from models import Bet, PlayerGameLog, Wallet
from services.markets import MARKET_TO_COLUMN

logger = logging.getLogger(__name__)


# Map stat_key (market_key) to the live boxscore field names
LIVE_STAT_FIELDS = {
    "player_points": "points",
    "player_rebounds": "reboundsTotal",
    "player_assists": "assists",
    "player_threes": "threePointersMade",
    "player_blocks": "blocks",
    "player_steals": "steals",
}


def extract_live_stats(stats: dict) -> dict:
    """Extract relevant stats from a live boxscore player statistics dict."""
    pts = stats.get("points", 0)
    reb = stats.get("reboundsTotal", 0)
    ast = stats.get("assists", 0)
    stl = stats.get("steals", 0)
    blk = stats.get("blocks", 0)
    fg3m = stats.get("threePointersMade", 0)

    # Parse minutesCalculated (ISO 8601 duration "PT36M20.00S") → float minutes
    import re as _re
    minutes_raw = stats.get("minutesCalculated", "PT0M0.00S")
    _m = _re.search(r"PT(\d+)M", minutes_raw or "")
    minutes_played = float(_m.group(1)) if _m else 0.0

    return {
        "pts": pts,
        "reb": reb,
        "ast": ast,
        "stl": stl,
        "blk": blk,
        "fg3m": fg3m,
        "pts_ast": pts + ast,
        "pts_reb": pts + reb,
        "ast_reb": ast + reb,
        "pts_ast_reb": pts + ast + reb,
        "minutes_played": minutes_played,
    }


def grade_pending_bets(db: Session) -> dict:
    """Grade all PENDING bets by comparing bet items against player game logs.

    Returns a summary dict with counts of graded/won/lost bets.
    """
    from sqlalchemy.orm import joinedload

    pending_bets = (
        db.query(Bet)
        .filter(Bet.status == "PENDING")
        .options(joinedload(Bet.items))
        .all()
    )

    if not pending_bets:
        return {"graded": 0, "won": 0, "lost": 0, "still_pending": 0}

    # Collect all game_ids and player_ids that need grading — for bulk pre-fetch
    game_ids_needed: set = set()
    player_ids_for_date: set = set()
    for bet in pending_bets:
        for item in bet.items:
            if item.result is not None or MARKET_TO_COLUMN.get(item.stat_key) is None:
                continue
            if item.game_id:
                game_ids_needed.add(item.game_id)
            elif item.game_date is not None:
                player_ids_for_date.add(item.player_id)

    # Bulk-fetch game logs by game_id
    gamelog_by_game_id: dict = {}
    if game_ids_needed:
        for log in db.query(PlayerGameLog).filter(PlayerGameLog.game_id.in_(game_ids_needed)).all():
            gamelog_by_game_id[(log.player_id, log.game_id)] = log

    # Bulk-fetch game logs for date-based fallback
    gamelog_by_date: dict = {}
    if player_ids_for_date:
        for log in db.query(PlayerGameLog).filter(PlayerGameLog.player_id.in_(player_ids_for_date)).all():
            if log.game_date:
                key = (log.player_id, log.game_date.date())
                gamelog_by_date.setdefault(key, log)

    # Live API fallback — for game_ids with no DB gamelog, try NBA Live boxscore
    # This covers bets from finished games where the gamelog refresh failed (rate limit, etc.)
    live_stats_by_player_game: dict = {}
    games_needing_live: set = set()
    for bet in pending_bets:
        for item in bet.items:
            if item.result is not None or MARKET_TO_COLUMN.get(item.stat_key) is None:
                continue
            if item.game_id and gamelog_by_game_id.get((item.player_id, item.game_id)) is None:
                games_needing_live.add(item.game_id)

    if games_needing_live:
        try:
            from clients import nba_live
            for game_id in games_needing_live:
                try:
                    data = nba_live.get_boxscore(game_id)  # cache Redis
                    game_info = data.get("game", {})
                    game_status = game_info.get("gameStatus", 1)
                    # Grade on Final (3) OR on live games (2) where an OVER can already
                    # be locked in — basketball stats never decrease, so if a player
                    # exceeded the line during the game the OVER bet is already won.
                    if game_status == 1:
                        continue  # not started yet
                    for team_key in ("homeTeam", "awayTeam"):
                        for p in game_info.get(team_key, {}).get("players", []):
                            person_id = p.get("personId")
                            if person_id is None:
                                continue
                            live_stats_by_player_game[(person_id, game_id)] = {
                                **extract_live_stats(p.get("statistics", {})),
                                "game_status": game_status,
                            }
                except Exception:
                    logger.warning("Live boxscore fallback failed for game %s", game_id)
        except ImportError:
            logger.warning("nba_api live module not available for grading fallback")

    # Bulk-fetch wallets for all users with pending bets
    user_ids = list({bet.user_id for bet in pending_bets})
    wallets: dict = {w.user_id: w for w in db.query(Wallet).filter(Wallet.user_id.in_(user_ids)).all()}

    graded = 0
    won = 0
    lost = 0

    for bet in pending_bets:
        all_graded = True
        any_lost = False

        for item in bet.items:
            # Skip items already graded from a previous run
            if item.result is not None:
                if item.result == "LOST":
                    any_lost = True
                continue

            # Resolve gamelog column from market_key stored in stat_key
            stat_column = MARKET_TO_COLUMN.get(item.stat_key)
            if stat_column is None:
                all_graded = False
                continue

            # Find matching game log from pre-fetched data
            gamelog = None
            if item.game_id:
                gamelog = gamelog_by_game_id.get((item.player_id, item.game_id))
            elif item.game_date is not None:
                date_key = item.game_date.date() if hasattr(item.game_date, "date") else item.game_date
                gamelog = gamelog_by_date.get((item.player_id, date_key))
            else:
                all_graded = False
                continue

            if gamelog is None:
                # Fallback: try live boxscore data
                live_stats = live_stats_by_player_game.get((item.player_id, item.game_id)) if item.game_id else None
                if live_stats is None:
                    all_graded = False
                    continue

                live_game_status = live_stats.get("game_status", 3)
                minutes_played = live_stats.get("minutes_played", 0)

                if minutes_played == 0 and live_game_status == 3:
                    item.result = "VOID"
                    continue

                stat_value = live_stats.get(stat_column)
                if stat_value is None:
                    all_graded = False
                    continue

                if item.selection == "OVER":
                    if stat_value > item.line:
                        # OVER already exceeded — locked in regardless of game status
                        item.result = "WON"
                    elif live_game_status == 3:
                        item.result = "LOST"
                    else:
                        # Still live, player hasn't reached line yet — wait
                        all_graded = False
                        continue
                elif item.selection == "UNDER":
                    if live_game_status != 3:
                        # Must wait for Final on UNDER — player could still score more
                        all_graded = False
                        continue
                    item.result = "WON" if stat_value < item.line else "LOST"
                else:
                    all_graded = False
                    continue

                if item.result == "LOST":
                    any_lost = True
                continue

            # DNP check — player didn't play, void the leg
            if gamelog.min is None or gamelog.min == 0:
                item.result = "VOID"
                continue  # neutral: doesn't affect any_lost or all_graded

            stat_value = getattr(gamelog, stat_column, None)
            if stat_value is None:
                all_graded = False
                continue

            # Compare stat vs line
            if item.selection == "OVER":
                item.result = "WON" if stat_value > item.line else "LOST"
            elif item.selection == "UNDER":
                item.result = "WON" if stat_value < item.line else "LOST"
            else:
                all_graded = False
                continue

            if item.result == "LOST":
                any_lost = True

        # Determine overall bet outcome
        # Use an atomic UPDATE with status='PENDING' guard to prevent double payout
        # from concurrent grade calls (race condition protection).
        from sqlalchemy import text as sa_text

        if any_lost:
            rows = db.execute(
                sa_text("UPDATE bets SET status='LOST' WHERE id=:id AND status='PENDING'"),
                {"id": bet.id},
            ).rowcount
            if rows:
                graded += 1
                lost += 1
        elif all_graded:
            active_items = [i for i in bet.items if i.result != "VOID"]
            if not active_items:
                rows = db.execute(
                    sa_text("UPDATE bets SET status='CANCELLED' WHERE id=:id AND status='PENDING'"),
                    {"id": bet.id},
                ).rowcount
                if rows:
                    graded += 1
                    wallet = wallets.get(bet.user_id)
                    if wallet:
                        wallet.balance += bet.wager_amount
            else:
                adjusted_odds = 1.0
                for i in active_items:
                    adjusted_odds *= i.odds
                adjusted_payout = bet.wager_amount * adjusted_odds
                rows = db.execute(
                    sa_text("UPDATE bets SET status='WON' WHERE id=:id AND status='PENDING'"),
                    {"id": bet.id},
                ).rowcount
                if rows:
                    graded += 1
                    won += 1
                    wallet = wallets.get(bet.user_id)
                    if wallet:
                        wallet.balance += adjusted_payout
        # else: stays PENDING (some items still unresolved)

    db.commit()

    return {"graded": graded, "won": won, "lost": lost, "still_pending": len(pending_bets) - graded}


def refresh_gamelogs_for_pending_bets(db: Session):
    """Fetch fresh NBA game logs for all players with ungraded pending bet items."""
    from services.nba_stats import NBAStatsService

    now = datetime.now()
    pending_bets = db.query(Bet).filter(Bet.status == "PENDING").all()
    player_ids_to_refresh = set()
    for bet in pending_bets:
        for item in bet.items:
            if item.result is None and item.game_date and item.game_date <= now:
                player_ids_to_refresh.add(item.player_id)

    if not player_ids_to_refresh:
        return

    stats_service = NBAStatsService(db)
    for player_id in player_ids_to_refresh:
        try:
            stats_service.update_player_gamelog(player_id, force=True)
            logger.info("Refreshed gamelog for player %s", player_id)
        except Exception:
            logger.warning("Failed to refresh gamelog for player %s", player_id)


def run_grading_job():
    """Standalone function called by the background scheduler."""
    db = SessionLocal()
    try:
        refresh_gamelogs_for_pending_bets(db)
        summary = grade_pending_bets(db)
        logger.info("Scheduled grading complete: %s", summary)
    except Exception:
        logger.exception("Error during scheduled grading")
    finally:
        db.close()
