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

    return {
        "player_name": player.name,
        "history": history,
        "prop_lines": prop_lines
    }
