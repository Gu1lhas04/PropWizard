from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import Player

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
            "position": p.position,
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
        "position": player.position,
    }
