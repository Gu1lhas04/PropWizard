from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import Player, PlayerProp
from services.nba_stats import NBAStatsService

router = APIRouter(prefix="/stats", tags=["stats"])

@router.get("/player/{player_id}/history")
def get_player_history(player_id: int, db: Session = Depends(get_db)):
    player = db.query(Player).filter(Player.id == player_id).first()
    if not player:
        raise HTTPException(status_code=404, detail="Player not found")

    service = NBAStatsService(db)
    
    # Atualiza logs
    service.update_player_gamelog(player_id)
    
    # Retorna histórico
    history = service.get_player_history(player_id)
    
    # Get current prop lines for this player
    prop_lines = {}
    
    # Fetch all props for this player
    props = db.query(PlayerProp).filter(PlayerProp.player_id == player_id).all()
    
    # If no props found, try to fetch from API
    if not props:
        from services.odds_api import OddsAPIService
        from routers.props import match_team_name
        
        if player.team:
            service_odds = OddsAPIService(db)
            events = service_odds.get_upcoming_nba_events()
            
            target_event_id = None
            for event in events:
                home_team = event["home_team"]
                away_team = event["away_team"]
                
                if match_team_name(player.team.name, home_team) or match_team_name(player.team.name, away_team):
                    target_event_id = event["id"]
                    break
            
            if target_event_id:
                print(f"Fetching fresh props for game {target_event_id} (Team: {player.team.name})")
                service_odds.fetch_and_cache_player_props(sport_event_id=target_event_id)
                # Re-query props
                props = db.query(PlayerProp).filter(PlayerProp.player_id == player_id).all()
                print(f"Props found after fetch: {len(props)}")
            else:
                print(f"No matching game found for team {player.team.name} in upcoming events.")
        else:
            print(f"Player {player.name} has no team assigned.")
    
    # Group by market
    market_props = {}
    for p in props:
        if p.market_key not in market_props:
            market_props[p.market_key] = []
        market_props[p.market_key].append(p)
        
    for market, p_list in market_props.items():
        # Find Over and Under
        over = next((p for p in p_list if p.description == "Over"), None)
        under = next((p for p in p_list if p.description == "Under"), None)
        
        if over:
            prop_lines[market] = {
                "line": over.point,
                "over_odds": over.price,
                "under_odds": under.price if under else None,
                "bookmaker": over.bookmaker
            }
    
    return {
        "player_name": player.name,
        "history": history,
        "prop_lines": prop_lines
    }
