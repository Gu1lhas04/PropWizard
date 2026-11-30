"""Rankings: classificação, defesa das equipas e defesa por posição (DvP)."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from database import get_db
from schemas import DvpResponse, StandingsResponse, TeamDefenseResponse
from services import rankings

router = APIRouter(prefix="/rankings", tags=["Rankings"])


@router.get("/standings", response_model=StandingsResponse)
def get_standings(db: Session = Depends(get_db)):
    """Classificação por conferência (época atual)."""
    return rankings.standings(db)


@router.get("/team-defense", response_model=TeamDefenseResponse)
def get_team_defense(db: Session = Depends(get_db)):
    """Pontos, ressaltos, assistências e triplos sofridos por jogo (1º = mais concede)."""
    return rankings.team_defense(db)


@router.get("/defense-vs-position", response_model=DvpResponse)
def get_defense_vs_position(
    position: str = Query("PG", description="PG, SG, SF, PF, C, G ou F"),
    db: Session = Depends(get_db),
):
    """Quanto cada equipa concede a uma posição, por jogo (1º = mais concede)."""
    return rankings.defense_vs_position(db, position)
