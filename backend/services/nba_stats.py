from clients.nba_proxy import nba_api_kwargs, reset_stats_session
from services.season import current_season
import re
import logging
import requests
from sqlalchemy.orm import Session
from models import PlayerGameLog, Player, Game
from nba_api.stats.endpoints import playergamelog
from datetime import datetime, timedelta
import time
from cache import cache_delete, cache_get, cache_set
from clients.nba_cdn import fetch_cdn_schedule

logger = logging.getLogger(__name__)

CACHE_TTL_SECONDS = 30 * 60    # 30 minutos após sucesso
RETRY_TTL_SECONDS = 5 * 60     # 5 minutos após falha

CDN_SCHEDULE_URL = "https://cdn.nba.com/static/json/staticData/scheduleLeagueV2_1.json"

class NBAStatsService:
    def __init__(self, db: Session):
        self.db = db

    def update_player_gamelog(self, player_id: int, force: bool = False):
        """
        Busca os últimos jogos do jogador na NBA API e salva no banco.
        Cache de 30min em memória para evitar chamadas repetidas.
        Passa force=True para ignorar o cache (usado pelo job de grading).
        """
        now = datetime.now()

        if not force:
            if cache_get(f"gamelog_updated:{player_id}"):
                return True
            if cache_get(f"gamelog_attempted:{player_id}"):
                return False

        cache_set(f"gamelog_attempted:{player_id}", 1, RETRY_TTL_SECONDS)

        try:
            season = current_season()

            # Delay para não estourar rate limit da NBA API
            time.sleep(0.6)

            gamelog = playergamelog.PlayerGameLog(player_id=player_id, season=season, timeout=20, **nba_api_kwargs())
            data_frames = gamelog.get_data_frames()
            
            if not data_frames or data_frames[0].empty:
                logger.info(f"No logs found for player {player_id} in season {season}")
                cache_set(f"gamelog_updated:{player_id}", 1, CACHE_TTL_SECONDS)
                return True

            df = data_frames[0]
            
            for index, row in df.iterrows():
                game_id = row['Game_ID']
                
                # Verifica se esse jogo já está salvo
                exists = self.db.query(PlayerGameLog).filter(
                    PlayerGameLog.player_id == player_id,
                    PlayerGameLog.game_id == game_id
                ).first()

                if not exists:
                    # Converter data "NOV 20, 2024" para datetime
                    game_date_str = row['GAME_DATE']
                    game_date = datetime.strptime(game_date_str, '%b %d, %Y')
                    
                    # Extract opponent from matchup (e.g., "LAL @ GSW" or "GSW vs. LAL")
                    matchup = row['MATCHUP']
                    opponent_abbr = None
                    if ' @ ' in matchup:
                        # Away game: "LAL @ GSW" -> opponent is GSW
                        opponent_abbr = matchup.split(' @ ')[1].strip()
                    elif ' vs. ' in matchup:
                        # Home game: "GSW vs. LAL" -> opponent is LAL
                        opponent_abbr = matchup.split(' vs. ')[1].strip()
                    
                    # Parse minutes "36:20" -> 36.33
                    min_val = None
                    try:
                        raw_min = row['MIN']
                        if isinstance(raw_min, str) and ':' in raw_min:
                            parts = raw_min.split(':')
                            min_val = round(int(parts[0]) + int(parts[1]) / 60, 1)
                        else:
                            min_val = round(float(raw_min), 1)
                    except Exception:
                        pass

                    # Calculate combined stats
                    pts = row['PTS']
                    ast = row['AST']
                    reb = row['REB']

                    log = PlayerGameLog(
                        player_id=player_id,
                        game_id=game_id,
                        game_date=game_date,
                        matchup=matchup,
                        wl=row['WL'],
                        min=min_val,
                        pts=pts,
                        ast=ast,
                        reb=reb,
                        stl=row['STL'],
                        blk=row['BLK'],
                        tov=row['TOV'],
                        fgm=row['FGM'],   # Added
                        fg3m=row['FG3M'],
                        fg3a=row['FG3A'], # Added
                        fga=row['FGA'],   # Added
                        
                        pts_ast=pts + ast,
                        pts_reb=pts + reb,
                        ast_reb=ast + reb,
                        pts_ast_reb=pts + ast + reb,
                        opponent_team_abbr=opponent_abbr
                    )
                    self.db.add(log)
            
            self.db.commit()
            cache_set(f"gamelog_updated:{player_id}", 1, CACHE_TTL_SECONDS)
            logger.info(f"Updated gamelogs for player {player_id}")
            return True

        except Exception as e:
            logger.warning(f"Error updating gamelog for player {player_id}: {e}")
            self.db.rollback()
            # deixar voltar a tentar já, com uma ligação nova (o stats.nba.com falha de forma intermitente)
            cache_delete(f"gamelog_attempted:{player_id}")
            reset_stats_session()
            return False

    def get_player_history(self, player_id: int, limit: int = 10, opponent: str = None,
                           without_teammate_ids: list[int] = None,
                           with_teammate_ids: list[int] = None):
        from sqlalchemy import func as sa_func
        subq = (
            self.db.query(sa_func.min(PlayerGameLog.id).label("min_id"))
            .filter(PlayerGameLog.player_id == player_id)
            .group_by(PlayerGameLog.game_id)
            .subquery()
        )
        query = (
            self.db.query(PlayerGameLog)
            .filter(PlayerGameLog.id == subq.c.min_id)
        )

        if without_teammate_ids:
            # Exclude games where any of these teammates played
            teammate_games_q = (
                self.db.query(PlayerGameLog.game_id)
                .filter(PlayerGameLog.player_id.in_(without_teammate_ids))
            )
            query = query.filter(PlayerGameLog.game_id.notin_(teammate_games_q))

        if with_teammate_ids:
            # Only include games where ALL specified teammates also played
            for tid in with_teammate_ids:
                teammate_games_q = (
                    self.db.query(PlayerGameLog.game_id)
                    .filter(PlayerGameLog.player_id == tid)
                )
                query = query.filter(PlayerGameLog.game_id.in_(teammate_games_q))

        if opponent:
            query = query.filter(PlayerGameLog.opponent_team_abbr == opponent)

        return (
            query.order_by(PlayerGameLog.game_date.desc())
            .limit(limit)
            .all()
        )


def _nba_id_from_image(image_url: str | None) -> int | None:
    """Extract NBA player ID from CDN image URL like .../203954.png."""
    if not image_url:
        return None
    m = re.search(r'/(\d+)\.png', image_url)
    return int(m.group(1)) if m else None


def run_gamelog_refresh_job():
    """Scheduler job: populates PlayerGameLog for games finished in the last 48h.

    Uses CDN schedule (no rate limits) to find Final games, then fetches each
    game's boxscore from the NBA Live API (live.nba.com — no blocking) to get
    per-player stats. Completely avoids stats.nba.com which gets rate-limited.
    """
    from nba_api.live.nba.endpoints import boxscore as live_boxscore
    from database import SessionLocal

    # --- 1. Fetch CDN schedule --------------------------------------------------
    try:
        cdn_data = fetch_cdn_schedule()
    except Exception:
        logger.exception("Gamelog refresh: failed to download CDN schedule.")
        return

    cutoff = datetime.utcnow() - timedelta(hours=72)
    recent_finals: list[dict] = []

    for date_entry in cdn_data.get("leagueSchedule", {}).get("gameDates", []):
        for g in date_entry.get("games", []):
            if g.get("gameStatus") != 3:
                continue
            # Use UTC tip-off time for accurate cutoff comparison
            raw_date = g.get("gameDateTimeUTC") or g.get("gameDateEst") or ""
            try:
                game_dt = datetime.fromisoformat(raw_date.replace("Z", ""))
            except Exception:
                continue
            if game_dt >= cutoff:
                recent_finals.append(g)

    if not recent_finals:
        logger.info("Gamelog refresh: no Final games in the CDN schedule in the last 48h.")
        return

    logger.info("Gamelog refresh: %d Final game(s) found in CDN schedule.", len(recent_finals))

    # --- 2. Build NBA player ID → DB Player map --------------------------------
    db: Session = SessionLocal()
    try:
        all_players = db.query(Player).filter(Player.image.isnot(None)).all()
        nba_to_player: dict[int, Player] = {}
        for p in all_players:
            nba_pid = _nba_id_from_image(p.image)
            if nba_pid:
                nba_to_player[nba_pid] = p
    except Exception:
        logger.exception("Gamelog refresh: failed to load player map.")
        db.close()
        return

    # --- 3. For each Final game, fetch Live boxscore and insert logs -----------
    total_inserted = 0

    for g in recent_finals:
        game_id = g.get("gameId")
        if not game_id:
            continue

        home_tricode = g.get("homeTeam", {}).get("teamTricode", "")
        away_tricode = g.get("awayTeam", {}).get("teamTricode", "")
        home_score_cdn = g.get("homeTeam", {}).get("score") or 0
        away_score_cdn = g.get("awayTeam", {}).get("score") or 0

        raw_date = g.get("gameDateEst") or g.get("gameDateTimeEst") or ""
        try:
            game_dt = datetime.fromisoformat(raw_date.replace("Z", ""))
        except Exception:
            game_dt = datetime.now()

        try:
            box = live_boxscore.BoxScore(game_id=game_id)
            box_data = box.get_dict().get("game", {})
        except Exception as e:
            logger.warning("Gamelog refresh: boxscore fetch failed for %s: %s", game_id, e)
            continue

        game_inserted = 0
        for team_key, my_tricode, opp_tricode, my_score, opp_score in [
            ("homeTeam",  home_tricode, away_tricode, home_score_cdn, away_score_cdn),
            ("awayTeam",  away_tricode, home_tricode, away_score_cdn, home_score_cdn),
        ]:
            team_data = box_data.get(team_key, {})

            for player_data in team_data.get("players", []):
                nba_pid = player_data.get("personId")
                db_player = nba_to_player.get(nba_pid)
                if not db_player:
                    continue

                stats = player_data.get("statistics", {})

                # Skip DNP (0 minutes)
                # Live boxscore uses "minutes" (PT04M23.00S) for finished games
                # and "minutesCalculated" (PT04M) for in-progress — handle both
                mins_raw = stats.get("minutes") or stats.get("minutesCalculated") or "PT0M"
                _m = re.search(r"PT(\d+)M(?:([\d.]+)S)?", mins_raw)
                mins = (int(_m.group(1)) + (float(_m.group(2)) / 60 if _m.group(2) else 0.0)) if _m else 0.0
                if mins < 1:
                    continue

                # Skip if already stored
                exists = db.query(PlayerGameLog).filter(
                    PlayerGameLog.player_id == db_player.id,
                    PlayerGameLog.game_id == game_id,
                ).first()
                if exists:
                    continue

                pts  = stats.get("points", 0) or 0
                reb  = stats.get("reboundsTotal", 0) or 0
                ast  = stats.get("assists", 0) or 0
                stl  = stats.get("steals", 0) or 0
                blk  = stats.get("blocks", 0) or 0
                tov  = stats.get("turnovers", 0) or 0
                fg3m = stats.get("threePointersMade", 0) or 0
                fg3a = stats.get("threePointersAttempted", 0) or 0
                fgm  = stats.get("fieldGoalsMade", 0) or 0
                fga  = stats.get("fieldGoalsAttempted", 0) or 0

                wl = "W" if my_score > opp_score else "L"
                matchup = (
                    f"{my_tricode} vs. {opp_tricode}"
                    if team_key == "homeTeam"
                    else f"{my_tricode} @ {opp_tricode}"
                )

                log = PlayerGameLog(
                    player_id=db_player.id,
                    game_id=game_id,
                    game_date=game_dt,
                    matchup=matchup,
                    wl=wl,
                    min=round(mins, 1),
                    pts=pts,
                    ast=ast,
                    reb=reb,
                    stl=stl,
                    blk=blk,
                    tov=tov,
                    fgm=fgm,
                    fg3m=fg3m,
                    fg3a=fg3a,
                    fga=fga,
                    pts_ast=pts + ast,
                    pts_reb=pts + reb,
                    ast_reb=ast + reb,
                    pts_ast_reb=pts + ast + reb,
                    opponent_team_abbr=opp_tricode,
                )
                db.add(log)
                game_inserted += 1

        try:
            db.commit()
            total_inserted += game_inserted
            if game_inserted:
                logger.info("Gamelog refresh: game %s → %d log(s) inserted.", game_id, game_inserted)
        except Exception:
            logger.exception("Gamelog refresh: DB commit failed for game %s.", game_id)
            db.rollback()

    db.close()
    logger.info("Gamelog refresh completed: %d total log(s) inserted.", total_inserted)
