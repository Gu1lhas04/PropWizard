import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models import Player
from services.positions import position_of

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/players", tags=["Players"])


@router.get("/")
def get_all_players(
    skip: int = 0,
    limit: int = 20,
    letter: str = None,
    db: Session = Depends(get_db)
):
    query = db.query(Player)

    if letter:
        query = query.filter(Player.name.ilike(f"{letter}%"))

    players = query.order_by(Player.name.asc()).offset(skip).limit(limit).all()

    result = []
    for p in players:
        result.append({
            "id": p.id,
            "name": p.name,
            "position": position_of(p),
            "imageUrl": p.image,
            "team": p.team.name if p.team else None,
            "team_id": p.team.id if p.team else None,
            "team_image": p.team.image if p.team else None,
        })
    return result


@router.get("/{player_id}")
def get_player(player_id: int, db: Session = Depends(get_db)):
    player = db.query(Player).filter(Player.id == player_id).first()

    if not player:
        raise HTTPException(status_code=404, detail="Player not found")

    return {
        "id": player.id,
        "name": player.name,
        "image": player.image,
        "team_id": player.team.id if player.team else None,
        "team_name": player.team.name if player.team else None,
        "team_image": player.team.image if player.team else None,
        "age": player.age,
        "height_cm": player.height_cm,
        "weight_kg": player.weight_kg,
        "position": position_of(player),
    }


@router.get("/{player_id}/teammates")
def get_teammates(player_id: int, db: Session = Depends(get_db)):
    """Get all teammates for a player (excluding the player themselves) with current status"""
    player = db.query(Player).filter(Player.id == player_id).first()
    if not player or not player.team_id:
        return []

    # Fetch teammates from DB
    teammates_db = (
        db.query(Player)
        .filter(Player.team_id == player.team_id, Player.id != player_id)
        .order_by(Player.name)
        .all()
    )

    # Fetch current lineups to get status
    from services.lineups_scraper import normalize_team_name, scrape_nba_lineups
    
    # We try to get today's lineups. 
    # TODO: In the future, pass a date or check next game date. For now, assume "today/upcoming".
    try:
        lineups_data = scrape_nba_lineups() 
        
        # Find the game for this team
        team_name = player.team.name
        relevant_game = None
        is_home = False
        
        if lineups_data and "games" in lineups_data:
            # Normalize team name for matching
            target_team_norm = normalize_team_name(team_name).lower()
            
            for game in lineups_data["games"]:
                home_norm = normalize_team_name(game.get("home_team", "")).lower()
                away_norm = normalize_team_name(game.get("away_team", "")).lower()
                
                if target_team_norm in home_norm or home_norm in target_team_norm:
                    relevant_game = game
                    is_home = True
                    break
                if target_team_norm in away_norm or away_norm in target_team_norm:
                    relevant_game = game
                    is_home = False
                    break
        
        # Create a map of player name -> status info
        status_map = {}
        if relevant_game:
            players_list = relevant_game.get("home_players" if is_home else "away_players", [])
            for p in players_list:
                # Normalize name from scraper to match DB name? 
                # Scraper names might be "L. James", DB "LeBron James".
                # Simple loose matching usually works better or exact match if scraper is good.
                # Rotowire usually has "LeBron James".
                p_name = p.get("name", "").lower()
                status_map[p_name] = {
                    "status": p.get("status", "unknown"),
                    "play_percentage": p.get("play_percentage", 0),
                    "is_starter": p.get("is_starter", False)
                }

    except Exception as e:
        logger.warning(f"Error fetching lineups for teammates: {e}")
        status_map = {}

    result = []
    for t in teammates_db:
        # Match with status map
        t_name_lower = t.name.lower()
        
        # Try exact match
        status_info = status_map.get(t_name_lower)
        
        # If not found, try partial match (e.g. Scraper: "G. Antetokounmpo", DB: "Giannis Antetokounmpo")
        if not status_info:
             for s_name, s_info in status_map.items():
                 # DB name contains Scraper name (e.g. "Giannis" contains "G."? No)
                 # Scraper "G. Antetokounmpo"
                 # DB "Giannis Antetokounmpo"
                 # Let's try last name match if unique? Risky.
                 # Let's stick to simple inclusion for now.
                 if s_name in t_name_lower or t_name_lower in s_name:
                     status_info = s_info
                     break
        
        # Default status if not found in lineups (likely bench/reserve not listed or scraper failed)
        if not status_info:
            status_info = {"status": "available", "play_percentage": 100} # Assume available if not listed as out/questionable? 
            # Or assume "unknown". Rotowire lists expected lineups + injuries. 
            # If not in expected lineup or injury list, might be deep bench.

        result.append({
            "id": t.id,
            "name": t.name,
            "image": t.image,
            "position": position_of(t),
            "status": status_info.get("status"),
            "play_percentage": status_info.get("play_percentage"),
            "is_starter": status_info.get("is_starter")
        })

    return result
