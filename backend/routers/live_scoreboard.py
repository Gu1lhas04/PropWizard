"""Placar ao vivo. Só HTTP: dados da cache Redis (worker) e formatação em services/."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from clients import nba_live
from database import get_db
from models import Team
from services.live_format import format_scoreboard

router = APIRouter()


@router.get("/live-scoreboard")
def get_live_scoreboard(db: Session = Depends(get_db)):
    """Jogos de hoje com resultado e relógio em tempo real."""
    try:
        data = nba_live.get_scoreboard()  # cache Redis (atualizada pelo worker)
    except Exception:
        raise HTTPException(status_code=503, detail="Placar ao vivo indisponível de momento") from None
    return format_scoreboard(data, db.query(Team).all())
