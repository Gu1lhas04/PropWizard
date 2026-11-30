"""Formas das respostas da API (response_model).

Servem três coisas: o OpenAPI descreve as respostas (o frontend gera os tipos
com `npm run gen:api`), o FastAPI valida o que sai, e o /docs documenta.
Todas as chaves vêm sempre na resposta; as que a BD permite vazias podem ser null.
"""
from datetime import datetime
from typing import Annotated, Literal, Optional

from pydantic import BaseModel, BeforeValidator, ConfigDict

# Texto sempre preenchido na prática (validado ao apostar); um null antigo vira "".
Text = Annotated[str, BeforeValidator(lambda v: v or "")]


# ── Sessão e carteira ────────────────────────────────────────────────────────
class MeResponse(BaseModel):
    id: int
    email: str
    subscription_tier: Literal["free", "premium"]
    subscription_expires_at: Optional[str]


class BalanceResponse(BaseModel):
    balance: float


# ── Apostas ─────────────────────────────────────────────────────────────────
class PlaceBetResponse(BaseModel):
    message: str
    new_balance: float
    bet_id: int


class BetHistoryItem(BaseModel):
    player_id: int
    player_name: Text
    player_image: Optional[str]
    team_abbr: str
    team_image: Optional[str]
    opponent: str
    opponent_image: Optional[str]
    matchup: Optional[str]
    stat_key: Text
    stat: Text
    line: float
    selection: str
    odds: float
    result: Optional[str]
    game_date: Optional[str]
    game_id: Optional[str]


class BetHistoryEntry(BaseModel):
    id: int
    wager: float
    odds: float
    payout: float
    status: str
    created_at: Optional[datetime]
    items: list[BetHistoryItem]


# ── Histórico do jogador ─────────────────────────────────────────────────────
class GameLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    player_id: Optional[int]
    game_id: Optional[str]
    game_date: Optional[datetime]
    matchup: Optional[str]
    wl: Optional[str]
    min: Optional[float]
    pts: Optional[int]
    ast: Optional[int]
    reb: Optional[int]
    stl: Optional[int]
    blk: Optional[int]
    tov: Optional[int]
    fgm: Optional[int]
    fga: Optional[int]
    fg3m: Optional[int]
    fg3a: Optional[int]
    pts_ast: Optional[int]
    pts_reb: Optional[int]
    ast_reb: Optional[int]
    pts_ast_reb: Optional[int]
    opponent_team_abbr: Optional[str]


class PropLineOut(BaseModel):
    line: float
    over_odds: Optional[float]
    under_odds: Optional[float]


class NextGameOut(BaseModel):
    opponent_team: Optional[str]
    opponent_team_id: Optional[int]
    opponent_abbr: Optional[str]
    opponent_image: Optional[str]
    game_date: Optional[str]
    game_id: str
    is_home: bool


class PlayerHistoryResponse(BaseModel):
    player_name: str
    history: list[GameLogOut]
    prop_lines: dict[str, PropLineOut]
    opponents: list[str]
    next_game: Optional[NextGameOut]
    # só traz as stats que a NBA tem para o jogador (potential_ast, reb_chances…)
    tracking_stats: dict[str, float]
    fetching: bool
