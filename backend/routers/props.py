from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import Player, PlayerProp

router = APIRouter(prefix="/props", tags=["props"])


@router.get("/player/{player_id}")
def get_player_props(player_id: int, db: Session = Depends(get_db)):
    """
    Retorna as props de um jogador pelo ID.
    """
    player = db.query(Player).filter(Player.id == player_id).first()
    if not player:
        raise HTTPException(status_code=404, detail="Player not found")

    # Buscar props pelo player_id OU pelo nome do jogador
    props = db.query(PlayerProp).filter(
        (PlayerProp.player_id == player_id) | (PlayerProp.player_name == player.name)
    ).all()

    # Agrupar por mercado
    grouped_props = {}
    for prop in props:
        if prop.market_key not in grouped_props:
            grouped_props[prop.market_key] = {
                "line": prop.line,
                "over_odds": prop.over_odds,
                "under_odds": prop.under_odds,
                "last_updated": prop.last_updated
            }

    return {
        "player_id": player.id,
        "player_name": player.name,
        "team": player.team.name if player.team else None,
        "props": grouped_props
    }


@router.get("/player/name/{player_name}")
def get_player_props_by_name(player_name: str, db: Session = Depends(get_db)):
    """
    Retorna as props de um jogador pelo nome.
    """
    props = db.query(PlayerProp).filter(
        PlayerProp.player_name.ilike(f"%{player_name}%")
    ).all()

    if not props:
        raise HTTPException(status_code=404, detail="No props found for this player")

    # Agrupar por mercado
    grouped_props = {}
    for prop in props:
        if prop.market_key not in grouped_props:
            grouped_props[prop.market_key] = {
                "line": prop.line,
                "over_odds": prop.over_odds,
                "under_odds": prop.under_odds,
                "last_updated": prop.last_updated
            }

    return {
        "player_name": props[0].player_name,
        "player_id": props[0].player_id,
        "props": grouped_props
    }


@router.get("/all")
def get_all_props(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """
    Retorna todas as props disponíveis.
    """
    props = db.query(PlayerProp).offset(skip).limit(limit).all()

    result = []
    for prop in props:
        result.append({
            "player_name": prop.player_name,
            "player_id": prop.player_id,
            "market_key": prop.market_key,
            "line": prop.line,
            "over_odds": prop.over_odds,
            "under_odds": prop.under_odds,
            "last_updated": prop.last_updated
        })

    return result
