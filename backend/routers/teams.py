from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models import Player, Team
from services.positions import position_of

router = APIRouter(prefix="/teams", tags=["Teams"])

# Endpoint: lista todas as equipas
@router.get("/")
def get_all_teams(db: Session = Depends(get_db)):
    teams = db.query(Team).order_by(Team.name.asc()).all()
    return [
        {
            "id": t.id,
            "name": t.name,
            "conference": t.conference,
            "wins": t.wins,
            "losses": t.losses,
            "image": t.image,
            "conf_rank": t.conf_rank,
        }
        for t in teams
    ]

# Endpoint: detalhes de uma equipa + roster
@router.get("/{team_id}")
def get_team_details(team_id: int, db: Session = Depends(get_db)):
    team = db.query(Team).filter(Team.id == team_id).first()
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")

    players = db.query(Player).filter(Player.team_id == team.id).all()
    roster = [
        {
            "id": p.id,
            "name": p.name,
            "position": position_of(p),
            "image": p.image,
            "age": p.age,
            "height_cm": p.height_cm,
            "weight_kg": p.weight_kg,
        }
        for p in players
    ]

    # Fetch next game
    from datetime import datetime

    from sqlalchemy import or_

    from models import Game
    
    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    next_game = db.query(Game).filter(
        or_(Game.home_team_id == team.id, Game.visitor_team_id == team.id),
        Game.game_date >= today
    ).order_by(Game.game_date.asc()).first()
    
    next_game_data = None
    if next_game:
        next_game_data = {
            "id": next_game.id,
            "date": next_game.game_date,
            "home_team": next_game.home_team.name,
            "visitor_team": next_game.visitor_team.name,
            "home_team_image": next_game.home_team.image,
            "visitor_team_image": next_game.visitor_team.image,
            "is_home": next_game.home_team_id == team.id
        }

    return {
        "id": team.id,
        "name": team.name,
        "conference": team.conference,
        "wins": team.wins,
        "losses": team.losses,
        "conf_rank": team.conf_rank,
        "image": team.image,
        "roster": roster,
        "next_game": next_game_data
    }
