from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import Game, Team
from datetime import date, datetime
from services.lineups_scraper import get_lineups_for_teams
from nba_api.stats.endpoints import boxscoretraditionalv2
import json

router = APIRouter(prefix="/games", tags=["Games"])

@router.get("/")
def get_games(date_str: str = None, db: Session = Depends(get_db)):
    query = db.query(Game)
    
    if date_str:
        try:
            # Parse date string YYYY-MM-DD
            target_date = datetime.strptime(date_str, "%Y-%m-%d").date()
            query = query.filter(Game.game_date >= target_date, Game.game_date < target_date.replace(day=target_date.day + 1))
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD")
    else:
        # Default to upcoming games
        today = datetime.now().date()
        query = query.filter(Game.game_date >= today)
        
        # Check if we have games for the next few days
        # If not, trigger fetch
        upcoming_count = query.count()
        if upcoming_count < 5: # Arbitrary threshold
            from services.nba_schedule import NBAScheduleService
            service = NBAScheduleService(db)
            service.update_upcoming_games(days=7)
            # Re-query
            query = db.query(Game).filter(Game.game_date >= today)

    games = query.order_by(Game.game_date.asc()).limit(50).all()
    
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
    
    # Fetch the game from database
    game = db.query(Game).filter(Game.id == game_id).first()
    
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


from nba_api.live.nba.endpoints import boxscore

@router.get("/{game_id}/boxscore")
def get_game_boxscore(game_id: int, db: Session = Depends(get_db)):
    """
    Get live boxscore for a specific game using NBA API Live Endpoint
    """
    # Fetch the game from database
    game = db.query(Game).filter(Game.id == game_id).first()
    
    nba_game_id = None
    if game:
        nba_game_id = game.nba_game_id
    else:
        # Fallback: assume game_id is the int version of nba_game_id
        # NBA Game IDs are 10 digits, usually starting with 00
        nba_game_id = f"{game_id:010d}"
        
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
        print(f"Error fetching boxscore: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{game_id}/shots")
def get_game_shots(game_id: int, db: Session = Depends(get_db)):
    """
    Get live shot data for a specific game using NBA API PlayByPlay
    """
    # Fetch the game from database
    game = db.query(Game).filter(Game.id == game_id).first()
    
    nba_game_id = None
    if game:
        nba_game_id = game.nba_game_id
    else:
        nba_game_id = f"{game_id:010d}"
        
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
        print(f"Error fetching shots: {e}")
        raise HTTPException(status_code=500, detail=f"Error fetching boxscore: {str(e)}")

@router.get("/{game_id}/playbyplay")
def get_game_playbyplay(game_id: int, db: Session = Depends(get_db)):
    """
    Get play-by-play data for a specific game
    Returns all plays with detailed information including scoring plays and assists
    """
    # Fetch the game from database
    game = db.query(Game).filter(Game.id == game_id).first()
    
    nba_game_id = None
    if game:
        nba_game_id = game.nba_game_id
    else:
        nba_game_id = f"{game_id:010d}"
        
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
            print(f"Live endpoint failed, trying playbyplayv2: {e}")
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
        print(f"Error fetching play-by-play: {e}")
        raise HTTPException(status_code=500, detail=f"Error fetching play-by-play: {str(e)}")
