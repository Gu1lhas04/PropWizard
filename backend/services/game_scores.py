"""Preenche resultados em falta de uma data, a partir do ScoreboardV2 da NBA."""
import logging
import time
from datetime import date, datetime
from zoneinfo import ZoneInfo

from nba_api.stats.endpoints import scoreboardv2
from sqlalchemy.orm import Session

from clients.nba_proxy import nba_api_kwargs, reset_stats_session
from models import Game

logger = logging.getLogger(__name__)

LISBON = ZoneInfo("Europe/Lisbon")


def update_scores_for_date(db: Session, target_date: date):
    """Fetch scores from NBA API for a past date and update the DB.
    Also inserts game records that are missing from the DB.
    """
    # Use the same Lisbon timezone as get_games for consistent date filtering
    start_dt = datetime.combine(target_date, datetime.min.time()).replace(tzinfo=LISBON)
    end_dt = datetime.combine(target_date, datetime.max.time()).replace(tzinfo=LISBON)

    total_games = db.query(Game).filter(
        Game.game_date >= start_dt,
        Game.game_date <= end_dt,
    ).count()
    games_without_scores = db.query(Game).filter(
        Game.game_date >= start_dt,
        Game.game_date <= end_dt,
        Game.home_score.is_(None),
    ).count()

    # Skip if we have games and all have scores already
    if total_games > 0 and games_without_scores == 0:
        return

    try:
        date_str = target_date.strftime("%m/%d/%Y")
        time.sleep(0.6)
        sb = scoreboardv2.ScoreboardV2(game_date=date_str, timeout=30, **nba_api_kwargs())
        data = sb.get_dict()

        result_sets = data.get("resultSets", [])
        if not result_sets:
            return

        game_header = None
        line_score = None
        for rs in result_sets:
            if rs.get("name") == "GameHeader":
                game_header = rs
            elif rs.get("name") == "LineScore":
                line_score = rs

        def get_idx(headers, name):
            try:
                return headers.index(name)
            except ValueError:
                return None

        # Insert missing game records from GameHeader
        if game_header and total_games == 0:
            from services.nba_schedule import NBAScheduleService
            svc = NBAScheduleService(db)
            gh_headers = game_header["headers"]
            game_date_idx = get_idx(gh_headers, "GAME_DATE_EST")
            game_id_idx_gh = get_idx(gh_headers, "GAME_ID")
            status_idx = get_idx(gh_headers, "GAME_STATUS_TEXT")
            home_id_idx = get_idx(gh_headers, "HOME_TEAM_ID")
            visitor_id_idx = get_idx(gh_headers, "VISITOR_TEAM_ID")

            for row in game_header["rowSet"]:
                gid = row[game_id_idx_gh] if game_id_idx_gh is not None else None
                if not gid:
                    continue
                if db.query(Game).filter(Game.nba_game_id == gid).first():
                    continue

                home_nba_id = row[home_id_idx] if home_id_idx is not None else None
                visitor_nba_id = row[visitor_id_idx] if visitor_id_idx is not None else None
                status_text = (row[status_idx] or "") if status_idx is not None else ""
                raw_date = row[game_date_idx] if game_date_idx is not None else None

                home = svc._get_team_by_nba_id(home_nba_id) if home_nba_id else None
                visitor = svc._get_team_by_nba_id(visitor_nba_id) if visitor_nba_id else None

                if home and visitor:
                    try:
                        gd = datetime.strptime(raw_date, "%Y-%m-%dT%H:%M:%S") if raw_date else start_dt.replace(tzinfo=None)
                    except Exception:
                        gd = start_dt.replace(tzinfo=None)
                    db.add(Game(
                        nba_game_id=gid,
                        game_date=gd,
                        status=status_text,
                        home_team_id=home.id,
                        visitor_team_id=visitor.id,
                    ))
            db.commit()

        if not line_score:
            return

        ls_headers = line_score["headers"]
        ls_rows = line_score["rowSet"]

        game_id_idx = get_idx(ls_headers, "GAME_ID")
        team_id_idx = get_idx(ls_headers, "TEAM_ID")
        pts_idx = get_idx(ls_headers, "PTS")

        if game_id_idx is None or pts_idx is None:
            return

        scores = {}
        for row in ls_rows:
            gid = row[game_id_idx]
            tid = row[team_id_idx] if team_id_idx is not None else None
            pts = row[pts_idx]
            if gid not in scores:
                scores[gid] = []
            scores[gid].append({"team_id": tid, "pts": pts})

        statuses = {}
        if game_header:
            gh_headers = game_header["headers"]
            gh_game_id_idx = get_idx(gh_headers, "GAME_ID")
            gh_status_idx = get_idx(gh_headers, "GAME_STATUS_TEXT")
            if gh_game_id_idx is not None and gh_status_idx is not None:
                for row in game_header["rowSet"]:
                    statuses[row[gh_game_id_idx]] = (row[gh_status_idx] or "").strip()

        for gid, team_scores in scores.items():
            db_game = db.query(Game).filter(Game.nba_game_id == gid).first()
            if not db_game:
                continue

            if len(team_scores) == 2:
                for ts in team_scores:
                    if ts["team_id"] and db_game.home_team_id and ts["team_id"] == db_game.home_team_id:
                        db_game.home_score = ts["pts"]
                    elif ts["team_id"] and db_game.visitor_team_id and ts["team_id"] == db_game.visitor_team_id:
                        db_game.visitor_score = ts["pts"]

                if db_game.home_score is None and db_game.visitor_score is None:
                    db_game.visitor_score = team_scores[0]["pts"]
                    db_game.home_score = team_scores[1]["pts"]

            status_text = statuses.get(gid)
            if status_text and status_text.lower() == "final":
                db_game.status = "Final"

        db.commit()
        logger.info(f"Updated scores for {target_date}")
    except Exception as e:
        logger.warning(f"Error updating scores for {target_date}: {e}")
        reset_stats_session()
        db.rollback()
