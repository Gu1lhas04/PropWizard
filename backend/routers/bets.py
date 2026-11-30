"""Rotas de apostas. Só HTTP e validação do pedido: a lógica está em services/."""
import math
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from cache import run_once_per
from database import get_db
from dependencies import get_current_user
from models import User
from schemas import BetHistoryEntry, PlaceBetResponse
from services import bets as bets_service
from services.bet_grading import grade_pending_bets
from services.bet_rules import MAX_ITEMS_PER_BET, MAX_LINE, MAX_ODDS, MAX_WAGER, MIN_ODDS, MIN_WAGER
from services.markets import MARKET_TO_COLUMN

router = APIRouter(prefix="/bets", tags=["Bets"])

GRADE_THROTTLE_SECONDS = 30


class BetItemSchema(BaseModel):
    player_id: int = Field(gt=0)
    player_name: str = Field(min_length=1, max_length=120)
    stat_key: str
    stat_label: str = Field(min_length=1, max_length=60)
    line: float = Field(ge=0, le=MAX_LINE)
    selection: str  # "over" or "under"
    odds: float = Field(ge=MIN_ODDS, le=MAX_ODDS)
    game_date: Optional[str] = None
    opponent_team_id: Optional[int] = None
    opponent_team_name: Optional[str] = Field(default=None, max_length=60)
    game_id: Optional[str] = Field(default=None, max_length=20)

    @field_validator("stat_key")
    @classmethod
    def _valid_market(cls, v: str) -> str:
        if v not in MARKET_TO_COLUMN:
            raise ValueError(f"Mercado não suportado: {v}")
        return v

    @field_validator("selection")
    @classmethod
    def _valid_selection(cls, v: str) -> str:
        v = v.strip().upper()
        if v not in ("OVER", "UNDER"):
            raise ValueError("selection tem de ser 'over' ou 'under'")
        return v

    @field_validator("line", "odds", mode="after")
    @classmethod
    def _finite(cls, v: float) -> float:
        if not math.isfinite(v):
            raise ValueError("Valor numérico inválido")
        return v

    @field_validator("game_date")
    @classmethod
    def _valid_date(cls, v: Optional[str]) -> Optional[str]:
        if v is None or v == "":
            return None
        try:
            datetime.fromisoformat(v.replace("Z", "+00:00"))
        except ValueError:
            raise ValueError("game_date inválida")
        return v


class PlaceBetSchema(BaseModel):
    wager: float = Field(ge=MIN_WAGER, le=MAX_WAGER)
    items: List[BetItemSchema] = Field(min_length=1, max_length=MAX_ITEMS_PER_BET)

    @field_validator("wager", mode="after")
    @classmethod
    def _round_wager(cls, v: float) -> float:
        if not math.isfinite(v):
            raise ValueError("Valor de aposta inválido")
        return round(v, 2)


@router.post("/place", response_model=PlaceBetResponse)
def place_bet(bet_data: PlaceBetSchema, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return bets_service.place_bet(db, user, bet_data)


@router.get("/history", response_model=list[BetHistoryEntry])
def get_bet_history(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return bets_service.bet_history(db, user)


@router.post("/grade")
def grade_bets(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Avalia já as apostas pendentes (o frontend chama isto quando um jogo acaba).

    Não vai buscar gamelogs à NBA aqui — isso é do worker. Usa os gamelogs da BD e a
    cache do boxscore ao vivo. No máximo uma vez a cada 30s (entre todos os processos).
    """
    if not run_once_per("bets:grade", GRADE_THROTTLE_SECONDS):
        return {"message": "Grading already ran recently", "graded": 0, "won": 0, "lost": 0, "still_pending": None}
    summary = grade_pending_bets(db)
    return {"message": "Grading complete", **summary}


@router.post("/{bet_id}/cancel")
def cancel_bet(bet_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Cancela uma aposta PENDING do próprio utilizador (só antes dos jogos começarem)."""
    return bets_service.cancel_bet(db, user, bet_id)


@router.get("/live-stats")
def get_live_stats(
    player_ids: str = Query(..., description="Comma-separated player IDs"),
    game_ids: str = Query(..., description="Comma-separated NBA game IDs"),
):
    """Stats ao vivo dos jogadores pedidos (boxscore em cache Redis)."""
    return bets_service.live_stats(player_ids, game_ids)
