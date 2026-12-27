# api/search.py
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from database import get_db
from models import Player, Team
from services.positions import position_of

router = APIRouter(prefix="/api/search", tags=["Search"])

@router.get("/players")
def search_players(query: str = Query(..., min_length=1), db: Session = Depends(get_db)):
    results = db.query(Player).filter(Player.name.ilike(f"%{query}%")).all()

    return [
        {
            "player_id": p.id,
            "name": p.name,
            "image": p.image,
            "team_id": p.team_id,
            "team_name": p.team.name if p.team else None,
            "team_image": p.team.image if p.team else None,  # ← CORRETO
            "age": p.age,
            "height_cm": p.height_cm,
            "weight_kg": p.weight_kg,
            "position": position_of(p)
        }
        for p in results
    ]


@router.get("/teams")
def search_teams(query: str = Query(..., min_length=1), db: Session = Depends(get_db)):
    results = db.query(Team).filter(Team.name.ilike(f"%{query}%")).all()

    return [
        {
            "team_id": t.id,
            "name": t.name,
            "image": t.image
        }
        for t in results
    ]
