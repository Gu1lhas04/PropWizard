"""Nome público, classificação geral e ligas privadas entre amigos."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from database import get_db
from dependencies import get_current_user
from models import User
from schemas import (
    CreateLeagueRequest,
    JoinLeagueRequest,
    LeaderboardResponse,
    LeagueDetail,
    LeagueSummary,
    UsernameRequest,
)
from services import leagues

router = APIRouter(tags=["Ligas"])

Period = Query("7d", pattern="^(7d|30d|all)$")


@router.put("/profile/username")
def set_username(body: UsernameRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    leagues.set_username(db, user, body.username)
    return {"username": user.username}


@router.get("/leaderboard", response_model=LeaderboardResponse)
def get_leaderboard(period: str = Period, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Top 50 por lucro (só quem tem nome público) e a tua posição."""
    return leagues.leaderboard(db, user, period)


@router.get("/leagues", response_model=list[LeagueSummary])
def list_leagues(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return leagues.my_leagues(db, user)


@router.post("/leagues", response_model=LeagueSummary)
def create_league(body: CreateLeagueRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return leagues.create_league(db, user, body.name)


@router.post("/leagues/join", response_model=LeagueSummary)
def join_league(body: JoinLeagueRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return leagues.join_league(db, user, body.code)


@router.get("/leagues/{league_id}", response_model=LeagueDetail)
def get_league(league_id: int, period: str = Period, user: User = Depends(get_current_user),
               db: Session = Depends(get_db)):
    return leagues.league_table(db, user, league_id, period)


@router.delete("/leagues/{league_id}/membership", status_code=204)
def leave_league(league_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    leagues.leave_league(db, user, league_id)
