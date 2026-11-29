from clients.nba_proxy import nba_api_kwargs, reset_stats_session
import logging
from sqlalchemy import or_
from sqlalchemy.orm import Session
from models import Game, Team
from nba_api.stats.endpoints import scoreboardv2
from nba_api.stats.static import teams as nba_teams
from datetime import datetime, timedelta, timezone
import time
from clients.nba_cdn import fetch_cdn_schedule

logger = logging.getLogger(__name__)


class NBAScheduleService:
    def __init__(self, db: Session):
        self.db = db
        self.nba_teams_map = {t['id']: t for t in nba_teams.get_teams()}

    def _get_team_by_nba_id(self, nba_id: int):
        """Finds a team in the DB by NBA ID, or fuzzy match by name."""
        info = self.nba_teams_map.get(nba_id)
        if not info:
            return None

        full = info["full_name"]
        nick = info["nickname"]

        # Try finding by exact name match (or partial)
        t = self.db.query(Team).filter(Team.name.ilike(f"%{full}%")).first()
        if t: return t
        
        t = self.db.query(Team).filter(Team.name.ilike(f"%{nick}%")).first()
        if t: return t

        return None

    def update_upcoming_games(self, days: int = 7, start_offset: int = 0):
        """
        Fetches games for the next 'days' days from NBA API and saves to DB.
        start_offset=-1 includes yesterday so completed games get status "Final".
        """
        today = datetime.now()

        logger.info(f"Updating schedule for {days} days (offset={start_offset}) starting {today.strftime('%Y-%m-%d')}")

        for i in range(start_offset, days):
            date_obj = today + timedelta(days=i)
            date_str = date_obj.strftime('%Y-%m-%d')
            
            try:
                # Fetch scoreboard for the date
                board = scoreboardv2.ScoreboardV2(game_date=date_str, timeout=30, **nba_api_kwargs())
                games_data = board.game_header.get_dict()['data']
                
                if not games_data:
                    logger.info(f"No games found for {date_str}")
                    continue

                for g in games_data:
                    nba_game_id = g[2] # GAME_ID
                    status_text = g[4] # GAME_STATUS_TEXT
                    home_id_nba = g[6] # HOME_TEAM_ID
                    visitor_id_nba = g[7] # VISITOR_TEAM_ID
                    
                    # Check if game exists
                    game = self.db.query(Game).filter(Game.nba_game_id == nba_game_id).first()
                    
                    if not game:
                        # Map teams
                        home = self._get_team_by_nba_id(home_id_nba)
                        visitor = self._get_team_by_nba_id(visitor_id_nba)
                        
                        if home and visitor:
                            # Parse date
                            try:
                                game_date = datetime.strptime(g[0], "%Y-%m-%dT%H:%M:%S")
                            except:
                                game_date = date_obj

                            game = Game(
                                nba_game_id=nba_game_id,
                                game_date=game_date,
                                status=status_text,
                                home_team_id=home.id,
                                visitor_team_id=visitor.id,
                                home_score=None,
                                visitor_score=None,
                            )
                            self.db.add(game)
                            logger.info(f"Saved game: {visitor.name} @ {home.name} on {date_str}")
                    else:
                        # Update status if needed
                        if game.status != status_text:
                            game.status = status_text
                            
                self.db.commit()
                time.sleep(0.6) # Rate limit

            except Exception as e:
                logger.warning(f"Error fetching schedule for {date_str}: {e}")
                reset_stats_session()
                self.db.rollback()


CDN_SCHEDULE_URL = "https://cdn.nba.com/static/json/staticData/scheduleLeagueV2_1.json"


def sync_tipoff_times(db: Session, data: dict) -> int:
    """Acerta a hora de início de todos os jogos da BD com o calendário do CDN.

    A carga inicial (ScoreboardV2) só guarda a data (meia-noite de Nova Iorque),
    por isso os jogos depois da meia-noite em Portugal apareciam no dia anterior.
    O CDN tem a hora exata em gameDateTimeUTC. Devolve quantos jogos mudaram.
    """
    tipoffs: dict[str, datetime] = {}
    for date_entry in data.get("leagueSchedule", {}).get("gameDates", []):
        for g in date_entry.get("games", []):
            gid, raw = g.get("gameId"), g.get("gameDateTimeUTC")
            if not gid or not raw:
                continue
            try:
                tipoffs[gid] = datetime.fromisoformat(raw.replace("Z", "+00:00"))
            except ValueError:
                continue
    if not tipoffs:
        return 0

    changed = 0
    for game in db.query(Game).filter(Game.nba_game_id.in_(list(tipoffs))).all():
        tipoff = tipoffs[game.nba_game_id]
        current = game.game_date
        if current is not None and current.tzinfo is None:
            current = current.replace(tzinfo=timezone.utc)
        if current != tipoff:
            game.game_date = tipoff
            changed += 1
    db.commit()
    return changed


def run_schedule_update_job():
    """
    Scheduled job (every 6h): updates game statuses and scores using the NBA CDN
    schedule (no rate limits, no blocking). Marks completed games as 'Final' in
    the DB and fills in scores for games played in the last 7 days.
    Uses CDN instead of stats.nba.com to avoid timeout issues.
    """
    import requests
    from database import SessionLocal

    db: Session = SessionLocal()
    try:
        data = fetch_cdn_schedule()

        fixed = sync_tipoff_times(db, data)
        if fixed:
            logger.info("Schedule update job: hora de início acertada em %d jogo(s).", fixed)

        today = datetime.now()
        past_cutoff = today - timedelta(days=7)
        future_cutoff = today + timedelta(days=8)

        # Build map of all games in our window from CDN
        cdn_games: dict = {}
        for date_entry in data.get("leagueSchedule", {}).get("gameDates", []):
            for g in date_entry.get("games", []):
                gid = g.get("gameId")
                if not gid:
                    continue
                raw_date = g.get("gameDateEst") or g.get("gameDateTimeEst") or ""
                try:
                    game_dt = datetime.fromisoformat(raw_date.replace("Z", ""))
                except Exception:
                    continue
                if past_cutoff <= game_dt <= future_cutoff:
                    cdn_games[gid] = {
                        "home_score": g.get("homeTeam", {}).get("score"),
                        "away_score": g.get("awayTeam", {}).get("score"),
                        "status": g.get("gameStatusText", "").strip(),
                        "is_final": g.get("gameStatus") == 3,
                    }

        if not cdn_games:
            logger.info("Schedule update job: no games found in CDN window.")
            return

        # Update existing DB games that need their status/scores refreshed
        games_in_window = (
            db.query(Game)
            .filter(
                Game.game_date >= past_cutoff,
                Game.game_date <= future_cutoff,
            )
            .all()
        )

        updated = 0
        for game in games_in_window:
            info = cdn_games.get(game.nba_game_id) or cdn_games.get((game.nba_game_id or "").zfill(10))
            if not info or not info["is_final"]:
                continue
            changed = False
            if info["status"] and not game.status.lower().startswith("final"):
                game.status = info["status"]
                changed = True
            if info["home_score"] is not None and game.home_score != info["home_score"]:
                game.home_score = info["home_score"]
                game.visitor_score = info["away_score"]
                changed = True
            if changed:
                updated += 1

        db.commit()
        logger.info("Schedule update job: updated %d game(s) to Final.", updated)

    except Exception:
        logger.exception("Schedule update job failed.")
        db.rollback()
    finally:
        db.close()


def run_scores_update_job():
    """
    Scheduled job (every hour): finds all past games with missing scores
    and updates them from the NBA CDN schedule (cdn.nba.com — no rate limits).
    One HTTP request covers the entire season.
    """
    import requests
    from database import SessionLocal

    db: Session = SessionLocal()
    try:
        today_midnight = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)

        games_missing = (
            db.query(Game)
            .filter(
                Game.game_date < today_midnight,
                # sem estado "Final" OU marcados "Final" mas sem resultado (ex: carga inicial)
                or_(~Game.status.ilike("%final%"), Game.home_score.is_(None)),
            )
            .all()
        )

        if not games_missing:
            logger.info("Scores update job: no games with missing scores.")
            return

        logger.info("Scores update job: %d game(s) missing scores. Fetching CDN schedule...", len(games_missing))

        data = fetch_cdn_schedule()

        # Build gameId -> score info map
        schedule: dict = {}
        for game_date in data.get("leagueSchedule", {}).get("gameDates", []):
            for g in game_date.get("games", []):
                gid = g.get("gameId")
                if not gid:
                    continue
                home = g.get("homeTeam", {})
                away = g.get("awayTeam", {})
                schedule[gid] = {
                    "home_score": home.get("score"),
                    "away_score": away.get("score"),
                    "status": g.get("gameStatusText", ""),
                    "is_final": g.get("gameStatus") == 3,
                }

        updated = 0
        not_found = 0
        for game in games_missing:
            gid = game.nba_game_id
            if not gid:
                continue
            info = schedule.get(gid) or schedule.get(gid.zfill(10))
            if not info:
                not_found += 1
                continue
            if not info["is_final"]:
                continue
            if info["home_score"] is not None:
                game.home_score = info["home_score"]
            if info["away_score"] is not None:
                game.visitor_score = info["away_score"]
            if info["status"]:
                game.status = info["status"]
            updated += 1

        db.commit()
        logger.info("Scores update job: updated %d game(s). Not in schedule: %d.", updated, not_found)

    except Exception:
        logger.exception("Scores update job: unexpected error.")
        db.rollback()
    finally:
        db.close()
