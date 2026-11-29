from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func as sa_func
from database import get_db
from models import Game, Team
from datetime import date, datetime
from services.lineups_scraper import get_lineups_for_teams
from nba_api.stats.endpoints import boxscoretraditionalv2, scoreboardv2
import json
import time
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/games", tags=["Games"])


def _update_scores_for_date(db: Session, target_date: date):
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
        sb = scoreboardv2.ScoreboardV2(game_date=date_str, timeout=10)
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
        db.rollback()


def _find_game(db: Session, game_id) -> Game | None:
    """Find a game by nba_game_id (with/without zero-padding) or internal id."""
    game_id_str = str(game_id)
    # Try exact match on nba_game_id
    game = db.query(Game).filter(Game.nba_game_id == game_id_str).first()
    if game:
        return game
    # Try zero-padded to 10 digits (NBA format: "0022500789")
    padded = game_id_str.zfill(10)
    game = db.query(Game).filter(Game.nba_game_id == padded).first()
    if game:
        return game
    # Fallback: try internal id
    try:
        return db.query(Game).filter(Game.id == int(game_id)).first()
    except (ValueError, TypeError):
        return None


from zoneinfo import ZoneInfo

# Define Timezones
ET = ZoneInfo("America/New_York")
LISBON = ZoneInfo("Europe/Lisbon")

@router.get("/")
def get_games(date_str: str = None, db: Session = Depends(get_db)):
    query = db.query(Game)
    
    if date_str:
        try:
            # Parse date string YYYY-MM-DD
            target_date = datetime.strptime(date_str, "%Y-%m-%d").date()
            
            # OPTION 2: STRICT LISBON CALENDAR
            # We want games that happen between 00:00:00 and 23:59:59 Lisbon Time on this date.
            
            # Construct naive datetime at midnight
            start_naive = datetime.combine(target_date, datetime.min.time())
            end_naive = datetime.combine(target_date, datetime.max.time())
            
            # Make them timezone aware (Lisbon)
            start_dt = start_naive.replace(tzinfo=LISBON)
            end_dt = end_naive.replace(tzinfo=LISBON)
            
            query = query.filter(Game.game_date >= start_dt, Game.game_date <= end_dt)

            # Auto-update scores for past dates
            today = datetime.now().date()
            if target_date < today:
                _update_scores_for_date(db, target_date)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD")
    else:
        # Default to upcoming games
        today = datetime.now().date()
        query = query.filter(Game.game_date >= today)
        
        # Check if we have games for the next few days
        upcoming_count = query.count()
        if upcoming_count < 5: 
            from services.nba_schedule import NBAScheduleService
            service = NBAScheduleService(db)
            service.update_upcoming_games(days=7)
            # Re-query
            query = db.query(Game).filter(Game.game_date >= today)

    games = query.order_by(Game.game_date.asc()).all()
    
    result = []
    for g in games:
        result.append({
            "id": g.id,
            "nba_game_id": g.nba_game_id,
            "game_date": g.game_date,
            "status": g.status,
            "home_team": g.home_team.name if g.home_team else "Unknown",
            "home_team_image": g.home_team.image if g.home_team else None,
            "home_score": g.home_score,
            "visitor_team": g.visitor_team.name if g.visitor_team else "Unknown",
            "visitor_team_image": g.visitor_team.image if g.visitor_team else None,
            "visitor_score": g.visitor_score
        })
    
    return result


@router.get("/{game_id}/lineups")
def get_game_lineups(game_id: int, db: Session = Depends(get_db)):
    """
    Get lineups for a specific game by scraping Rotowire and matching with database players
    """
    from models import Player
    from difflib import SequenceMatcher
    
    game = _find_game(db, game_id)
    if not game:
        raise HTTPException(status_code=404, detail="Game not found")

    # Get team names
    away_team = game.visitor_team.name if game.visitor_team else "Unknown"
    home_team = game.home_team.name if game.home_team else "Unknown"
    
    # Get the game date for scraping
    game_date_str = game.game_date.strftime("%Y-%m-%d") if game.game_date else None
    
    try:
        # Scrape lineups from Rotowire
        lineups_data = get_lineups_for_teams(away_team, home_team, game_date_str)
        
        # Get all players from both teams for matching
        away_team_id = game.visitor_team_id
        home_team_id = game.home_team_id
        
        db_players = []
        if away_team_id:
            db_players.extend(db.query(Player).filter(Player.team_id == away_team_id).all())
        if home_team_id:
            db_players.extend(db.query(Player).filter(Player.team_id == home_team_id).all())
        
        # Helper function to find best matching player
        def find_matching_player(player_name: str, db_players_list):
            """Find the best matching player from database using fuzzy matching"""
            best_match = None
            best_ratio = 0.0
            
            # Normalize the scraped name
            normalized_scraped = player_name.lower().strip()
            
            for db_player in db_players_list:
                # Use 'name' field from database
                db_name = db_player.name.lower().strip()
                
                # Calculate similarity ratio
                ratio = SequenceMatcher(None, normalized_scraped, db_name).ratio()
                
                # Also check if scraped name is a shortened version (e.g., "J. Miller" vs "Jordan Miller")
                # Split names and check initials
                scraped_parts = normalized_scraped.split()
                db_parts = db_name.split()
                
                # Boost ratio if last names match exactly
                if scraped_parts and db_parts and scraped_parts[-1] == db_parts[-1]:
                    ratio += 0.3
                
                if ratio > best_ratio:
                    best_ratio = ratio
                    best_match = db_player
            
            # Only return match if confidence is high enough (>= 0.6)
            return best_match if best_ratio >= 0.6 else None
        
        # Enrich lineup data with database player info
        for team_key in ['away_players', 'home_players']:
            if team_key in lineups_data:
                for player in lineups_data[team_key]:
                    matched_player = find_matching_player(player['name'], db_players)
                    if matched_player:
                        player['player_id'] = matched_player.id
                        player['image_url'] = matched_player.image
                        player['db_name'] = matched_player.name
        
        return {
            "game_id": game_id,
            "away_team": away_team,
            "home_team": home_team,
            "game_date": game_date_str,
            "lineups": lineups_data
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching lineups: {str(e)}")


@router.get("/{game_id}/info")
def get_game_info(game_id: str, db: Session = Depends(get_db)):
    """Return lightweight metadata for a single game (no external API calls)."""
    game = _find_game(db, game_id)
    if not game:
        raise HTTPException(status_code=404, detail="Game not found")

    return {
        "id": game.id,
        "nba_game_id": game.nba_game_id,
        "game_date": game.game_date,
        "status": game.status,
        "home_team_id": game.home_team_id,
        "home_team_name": game.home_team.name if game.home_team else "Unknown",
        "home_team_image": game.home_team.image if game.home_team else None,
        "visitor_team_id": game.visitor_team_id,
        "visitor_team_name": game.visitor_team.name if game.visitor_team else "Unknown",
        "visitor_team_image": game.visitor_team.image if game.visitor_team else None,
        "home_score": game.home_score,
        "visitor_score": game.visitor_score,
    }


@router.get("/{game_id}/head-to-head")
def get_head_to_head(game_id: int, db: Session = Depends(get_db)):
    """
    Return head-to-head record between the two teams in this game,
    based on finished games in the DB.
    """
    game = _find_game(db, game_id)
    if not game:
        raise HTTPException(status_code=404, detail="Game not found")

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


@router.get("/{game_id}/top-props")
def get_game_top_props(game_id: int, lookback: int = 10, db: Session = Depends(get_db)):
    """
    Return the best player props for a specific game, sorted by hit rate.
    Only includes players from the two teams in this game.
    """
    from models import Player, PlayerProp, PlayerGameLog

    game = _find_game(db, game_id)
    if not game:
        raise HTTPException(status_code=404, detail="Game not found")

    team_ids = [game.home_team_id, game.visitor_team_id]

    STAT_MAP = {
        "player_points": {"key": "pts", "label": "PTS"},
        "player_rebounds": {"key": "reb", "label": "REB"},
        "player_assists": {"key": "ast", "label": "AST"},
        "player_threes": {"key": "fg3m", "label": "3PM"},
        "player_blocks": {"key": "blk", "label": "BLK"},
        "player_steals": {"key": "stl", "label": "STL"},
        "player_points_rebounds_assists": {"key": "pts_ast_reb", "label": "PTS+AST+REB"},
        "player_points_assists": {"key": "pts_ast", "label": "PTS+AST"},
        "player_points_rebounds": {"key": "pts_reb", "label": "PTS+REB"},
        "player_rebounds_assists": {"key": "ast_reb", "label": "REB+AST"},
    }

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
    from sqlalchemy import or_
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

    results.sort(key=lambda x: x["hit_rate"], reverse=True)
    return results[:20]


from nba_api.live.nba.endpoints import boxscore

@router.get("/{game_id}/boxscore")
def get_game_boxscore(game_id: int, db: Session = Depends(get_db)):
    """
    Get live boxscore for a specific game using NBA API Live Endpoint
    """
    game = _find_game(db, game_id)
    nba_game_id = game.nba_game_id if game else f"{game_id:010d}"
        
    if not nba_game_id:
        raise HTTPException(status_code=400, detail="NBA Game ID not available")
    
    try:
        # Fetch boxscore from NBA Live API
        box = boxscore.BoxScore(game_id=nba_game_id)
        data = box.get_dict()
        
        game_info = data.get("game", {})
        
        import re

        # Helper to process players
        def process_players(players_data):
            processed = []
            for p in players_data:
                stats = p.get("statistics", {})
                
                # Parse minutes (PT24M10.00S -> 24:10)
                minutes_str = stats.get("minutes", "PT00M00.00S")
                formatted_minutes = "00:00"
                match = re.search(r'PT(\d+)M(\d+)\.', minutes_str)
                if match:
                    formatted_minutes = f"{match.group(1)}:{match.group(2)}"
                
                processed.append({
                    "personId": p.get("personId"),
                    "name": f"{p.get('firstName')} {p.get('familyName')}",
                    "jerseyNum": p.get("jerseyNum"),
                    "position": p.get("position"),
                    "starter": str(p.get("starter", "0")) == "1",
                    "oncourt": str(p.get("oncourt", "0")) == "1",
                    "played": str(p.get("played", "0")) == "1",
                    "status": p.get("status"),
                    "notPlayingReason": p.get("notPlayingReason"),
                    "notPlayingDescription": p.get("notPlayingDescription"),
                    
                    # Stats
                    "minutes": formatted_minutes,
                    "points": stats.get("points", 0),
                    "rebounds": stats.get("reboundsTotal", 0),
                    "reboundsOffensive": stats.get("reboundsOffensive", 0),
                    "reboundsDefensive": stats.get("reboundsDefensive", 0),
                    "assists": stats.get("assists", 0),
                    "steals": stats.get("steals", 0),
                    "blocks": stats.get("blocks", 0),
                    "turnovers": stats.get("turnovers", 0),
                    "fouls": stats.get("foulsPersonal", 0),
                    
                    # Shooting
                    "fgM": stats.get("fieldGoalsMade", 0),
                    "fgA": stats.get("fieldGoalsAttempted", 0),
                    "fgPct": stats.get("fieldGoalsPercentage", 0.0),
                    "fg3M": stats.get("threePointersMade", 0),
                    "fg3A": stats.get("threePointersAttempted", 0),
                    "fg3Pct": stats.get("threePointersPercentage", 0.0),
                    "ftM": stats.get("freeThrowsMade", 0),
                    "ftA": stats.get("freeThrowsAttempted", 0),
                    "ftPct": stats.get("freeThrowsPercentage", 0.0),
                })
            return processed

        home_team_data = game_info.get("homeTeam", {})
        away_team_data = game_info.get("awayTeam", {})

        return {
            "game_id": game_id,
            "nba_game_id": nba_game_id,
            "status": game_info.get("gameStatusText", game.status if game else "Unknown"),
            "period": game_info.get("period", 0),
            "clock": game_info.get("gameClock", ""),
            "home_team": {
                "teamId": home_team_data.get("teamId"),
                "name": f"{home_team_data.get('teamCity')} {home_team_data.get('teamName')}",
                "score": home_team_data.get("score", 0),
                "players": process_players(home_team_data.get("players", []))
            },
            "away_team": {
                "teamId": away_team_data.get("teamId"),
                "name": f"{away_team_data.get('teamCity')} {away_team_data.get('teamName')}",
                "score": away_team_data.get("score", 0),
                "players": process_players(away_team_data.get("players", []))
            }
        }
    except Exception as e:
        logger.warning(f"Error fetching boxscore: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{game_id}/shots")
def get_game_shots(game_id: int, db: Session = Depends(get_db)):
    """
    Get live shot data for a specific game using NBA API PlayByPlay
    """
    game = _find_game(db, game_id)
    nba_game_id = game.nba_game_id if game else f"{game_id:010d}"
        
    if not nba_game_id:
        raise HTTPException(status_code=400, detail="NBA Game ID not available")
    
    try:
        from nba_api.live.nba.endpoints import playbyplay
        pbp = playbyplay.PlayByPlay(game_id=nba_game_id)
        data = pbp.get_dict()
        
        actions = data.get('game', {}).get('actions', [])
        
        shots = []
        for action in actions:
            if action.get('isFieldGoal') == 1 and action.get('x') is not None:
                shots.append({
                    "personId": action.get("personId"),
                    "playerName": action.get("playerNameI"),
                    "teamId": action.get("teamId"),
                    "x": action.get("x"),
                    "y": action.get("y"),
                    "shotResult": action.get("shotResult"),
                    "actionType": action.get("actionType"),
                    "subType": action.get("subType"),
                    "period": action.get("period"),
                    "clock": action.get("clock"),
                    "description": action.get("description")
                })
                
        return shots
        
    except Exception as e:
        logger.warning(f"Error fetching shots: {e}")
        raise HTTPException(status_code=500, detail=f"Error fetching boxscore: {str(e)}")

@router.get("/{game_id}/playbyplay")
def get_game_playbyplay(game_id: int, db: Session = Depends(get_db)):
    """
    Get play-by-play data for a specific game
    Returns all plays with detailed information including scoring plays and assists
    """
    game = _find_game(db, game_id)
    nba_game_id = game.nba_game_id if game else f"{game_id:010d}"
        
    if not nba_game_id:
        raise HTTPException(status_code=400, detail="NBA Game ID not available")
    
    
    try:
        # Try fetching from live endpoint first (for live/recent games)
        try:
            from nba_api.live.nba.endpoints import playbyplay
            pbp = playbyplay.PlayByPlay(game_id=nba_game_id)
            data = pbp.get_dict()
            actions = data.get('game', {}).get('actions', [])
            
            plays = []
            for action in actions:
                # Extract basic info for all plays
                play_data = {
                    "actionNumber": action.get("actionNumber"),
                    "period": action.get("period"),
                    "clock": action.get("clock"),
                    "timeActual": action.get("timeActual"),
                    "teamId": action.get("teamId"),
                    "teamTricode": action.get("teamTricode"),
                    "personId": action.get("personId"),
                    "playerName": action.get("playerName"),
                    "playerNameI": action.get("playerNameI"),
                    "actionType": action.get("actionType"),
                    "subType": action.get("subType"),
                    "descriptor": action.get("descriptor"),
                    "description": action.get("description"),
                    "scoreHome": action.get("scoreHome"),
                    "scoreAway": action.get("scoreAway"),
                }
                
                # Add shot-specific data (Field Goals)
                if action.get('isFieldGoal') == 1:
                    play_data.update({
                        "isFieldGoal": True,
                        "shotResult": action.get("shotResult"),
                        "x": action.get("x"),
                        "y": action.get("y"),
                        "shotDistance": action.get("shotDistance"),
                        "pointsTotal": action.get("pointsTotal"),
                    })
                
                # Add Free Throw data
                if action.get('actionType') == 'freethrow' or (action.get('subType') and 'free throw' in str(action.get('subType')).lower()):
                     # Fallback: Check description if shotResult is missing or ambiguous
                     shot_result = action.get("shotResult")
                     if not shot_result:
                         desc = (action.get("description") or "") + (action.get("descriptor") or "")
                         if "Miss" in desc or "MISS" in desc:
                             shot_result = "Missed"
                         else:
                             shot_result = "Made"
                             
                     play_data.update({
                        "shotResult": shot_result,
                        "pointsTotal": action.get("pointsTotal"),
                    })
                
                # Add assist information
                if action.get("assistPersonId"):
                    play_data.update({
                        "assistPersonId": action.get("assistPersonId"),
                        "assistPlayerNameInitial": action.get("assistPlayerNameInitial"),
                        "assistTotal": action.get("assistTotal"),
                    })
                
                # Add rebound information
                if action.get("reboundTotal") is not None:
                    play_data.update({
                        "isRebound": True,
                        "reboundTotal": action.get("reboundTotal"),
                        "reboundDefensiveTotal": action.get("reboundDefensiveTotal"),
                        "reboundOffensiveTotal": action.get("reboundOffensiveTotal"),
                    })
                
                # Add steal information
                if action.get("stealPersonId"):
                    play_data.update({
                        "isSteal": True,
                        "stealPersonId": action.get("stealPersonId"),
                        "stealPlayerName": action.get("stealPlayerName"),
                    })
                
                # Add block information
                if action.get("blockPersonId"):
                    play_data.update({
                        "isBlock": True,
                        "blockPersonId": action.get("blockPersonId"),
                        "blockPlayerName": action.get("blockPlayerName"),
                    })
                
                # Add turnover information
                if action.get("turnover") or action.get("actionType") == "turnover":
                    play_data.update({
                        "isTurnover": True,
                        "turnoverTotal": action.get("turnoverTotal"),
                    })
                
                plays.append(play_data)
                
            return {
                "game_id": game_id,
                "nba_game_id": nba_game_id,
                "plays": plays
            }

        except Exception as e:
            logger.warning(f"Live endpoint failed, trying playbyplayv2: {e}")
            # Fallback to playbyplayv2 (for past games)
            from nba_api.stats.endpoints import playbyplayv2
            pbp = playbyplayv2.PlayByPlayV2(game_id=nba_game_id)
            data = pbp.get_dict()
            
            result_sets = data.get('resultSets', [])
            if not result_sets:
                raise Exception("No data found in playbyplayv2")
                
            headers = result_sets[0]['headers']
            row_set = result_sets[0]['rowSet']
            
            # Helper to get value by header name
            def get_val(row, header):
                try:
                    idx = headers.index(header)
                    return row[idx]
                except ValueError:
                    return None

            plays = []
            for row in row_set:
                # Map v2 data to our format
                # EVENTMSGTYPE: 1=Make, 2=Miss, 3=Free Throw, 4=Rebound, 5=Turnover, 6=Foul, 8=Substitution, 9=Timeout, 10=Jump Ball, 12=Start Period, 13=End Period
                event_type = get_val(row, 'EVENTMSGTYPE')
                action_type = get_val(row, 'EVENTMSGACTIONTYPE')
                
                # Determine shot result
                shot_result = None
                if event_type == 1: shot_result = "Made"
                elif event_type == 2: shot_result = "Missed"
                elif event_type == 3:
                    # For FTs, we need to check SCORE change or description, but v2 doesn't give easy "Made/Missed"
                    # Usually EVENTMSGTYPE 3 is FT. 
                    # We can infer from score change if we tracked it, but simpler:
                    # Check HOMEDESCRIPTION or VISITORDESCRIPTION for "MISS"
                    desc = (get_val(row, 'HOMEDESCRIPTION') or "") + (get_val(row, 'VISITORDESCRIPTION') or "")
                    shot_result = "Missed" if "MISS" in desc else "Made"

                play_data = {
                    "actionNumber": get_val(row, 'EVENTNUM'),
                    "period": get_val(row, 'PERIOD'),
                    "clock": get_val(row, 'PCTIMESTRING'), # Format: "11:23"
                    "timeActual": None, # Not available in v2
                    "teamId": get_val(row, 'PLAYER1_TEAM_ID'), # Usually player 1's team
                    "teamTricode": get_val(row, 'PLAYER1_TEAM_ABBREVIATION'),
                    "personId": get_val(row, 'PLAYER1_ID'),
                    "playerName": get_val(row, 'PLAYER1_NAME'),
                    "playerNameI": get_val(row, 'PLAYER1_NAME'), # Use full name as fallback
                    "actionType": "freethrow" if event_type == 3 else ("turnover" if event_type == 5 else str(event_type)),
                    "subType": None,
                    "descriptor": None,
                    "description": (get_val(row, 'HOMEDESCRIPTION') or "") + " " + (get_val(row, 'VISITORDESCRIPTION') or ""),
                    "scoreHome": get_val(row, 'SCORE') and get_val(row, 'SCORE').split(' - ')[1] if get_val(row, 'SCORE') else None,
                    "scoreAway": get_val(row, 'SCORE') and get_val(row, 'SCORE').split(' - ')[0] if get_val(row, 'SCORE') else None,
                }

                # Field Goals
                if event_type in [1, 2]:
                    play_data.update({
                        "isFieldGoal": True,
                        "shotResult": shot_result,
                        "pointsTotal": 2 if "3PT" not in str(get_val(row, 'HOMEDESCRIPTION') or "") + str(get_val(row, 'VISITORDESCRIPTION') or "") else 3
                    })
                    # Check for 3PT
                    desc = (get_val(row, 'HOMEDESCRIPTION') or "") + (get_val(row, 'VISITORDESCRIPTION') or "")
                    if "3PT" in desc:
                        play_data["actionType"] = "3pt"

                # Free Throws
                if event_type == 3:
                    play_data.update({
                        "shotResult": shot_result,
                        "pointsTotal": 1
                    })

                # Assists (Player 2 is usually the assister on a make)
                if event_type == 1 and get_val(row, 'PLAYER2_ID'):
                     play_data.update({
                        "assistPersonId": get_val(row, 'PLAYER2_ID'),
                        "assistPlayerNameInitial": get_val(row, 'PLAYER2_NAME'),
                    })

                # Rebounds
                if event_type == 4:
                    play_data.update({
                        "isRebound": True,
                        "reboundTotal": 1 # Placeholder
                    })

                # Steals (Player 2 steals from Player 1 on Turnover type 5)
                # Actually in v2: Turnover is type 5. Player 1 commits turnover. Player 2 (if present) steals.
                if event_type == 5:
                    play_data.update({
                        "isTurnover": True,
                    })
                    if get_val(row, 'PLAYER2_ID'):
                         play_data.update({
                            "isSteal": True, # This action is ALSO a steal for player 2
                            "stealPersonId": get_val(row, 'PLAYER2_ID'),
                            "stealPlayerName": get_val(row, 'PLAYER2_NAME'),
                        })

                # Blocks (Player 3 blocks Player 1 on Miss type 2?) 
                # V2 is tricky for blocks. Usually in description "BLOCK (Player Name)"
                if event_type == 2 and get_val(row, 'PLAYER3_ID'):
                     play_data.update({
                        "isBlock": True,
                        "blockPersonId": get_val(row, 'PLAYER3_ID'),
                        "blockPlayerName": get_val(row, 'PLAYER3_NAME'),
                    })

                plays.append(play_data)

            return {
                "game_id": game_id,
                "nba_game_id": nba_game_id,
                "plays": plays
            }

    except Exception as e:
        logger.warning(f"Error fetching play-by-play: {e}")
        raise HTTPException(status_code=500, detail=f"Error fetching play-by-play: {str(e)}")


@router.get("/{game_id}/blowout-risk")
def get_blowout_risk(game_id: int, db: Session = Depends(get_db)):
    """
    Calculate blowout risk using a multi-factor algorithm:
    - Factor 1: Win % gap (30%)
    - Factor 2: Blowout rate directional (25%)
    - Factor 3: Net PPG gap (20%)
    - Factor 4: Home advantage (10%)
    - Factor 5: Recent form (15%)
    """
    game = _find_game(db, game_id)
    if not game:
        raise HTTPException(status_code=404, detail="Game not found")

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
