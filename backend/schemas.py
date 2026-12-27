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
    username: Optional[str] = None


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
    # hora real do jogo (ISO, com fuso) e se o jogador joga em casa
    game_time: Optional[str] = None
    is_home: Optional[bool] = None


class BetHistoryEntry(BaseModel):
    id: int
    wager: float
    odds: float
    payout: float
    status: str
    created_at: Optional[datetime]
    items: list[BetHistoryItem]


# ── Ranking por posição do adversário (nas props) ───────────────────────────
class DvpInfo(BaseModel):
    """Lugar do adversário no ranking do que concede à posição do jogador.
    rank 1 = o que mais concede (favorável ao OVER)."""
    position: str
    rank: int
    total: int
    value: float
    opponent_abbr: str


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


class BookOffer(BaseModel):
    """A linha e as odds de uma casa de apostas para uma prop."""
    bookmaker: str
    line: float
    over_odds: Optional[float]
    under_odds: Optional[float]


class BlowoutInfo(BaseModel):
    """Risco de goleada do próximo jogo e minutos do jogador em goleadas (margem >= 15)."""
    risk_pct: float
    risk_label: str                    # BAIXO / MÉDIO / ALTO
    minutes_normal: Optional[float]    # média de minutos nos outros jogos
    minutes_blowout: Optional[float]   # média em goleadas (None com menos de 2)
    blowout_games: int


class Projection(BaseModel):
    """Projeção própria: minutos previstos × produção por minuto × fator do adversário."""
    value: float                      # valor projetado da estatística
    minutes: float                    # minutos previstos (já com o risco de goleada)
    opp_factor: float                 # 1.05 = o adversário concede 5% acima da média (já atenuado)
    edge: Optional[float]             # projeção − linha
    p_over: Optional[float]           # probabilidade estimada de over (0–1)
    p_under: Optional[float]
    ev_over: Optional[float]          # valor esperado por unidade à melhor odd (0.12 = +12%)
    ev_under: Optional[float]


class LinePoint(BaseModel):
    """Linha e odds de uma prop num momento (prop_line_history)."""
    at: str
    line: Optional[float]
    over_odds: Optional[float]
    under_odds: Optional[float]


class LineMovement(BaseModel):
    """Linha de abertura vs agora (desde a manhã a seguir ao último jogo)."""
    open_line: float
    open_over_odds: Optional[float]
    open_under_odds: Optional[float]
    opened_at: str
    line_change: float      # agora - abertura (ex: +1.0 subiu um ponto)
    changes: int            # quantas vezes a linha ou as odds mudaram


class PropLineOut(BaseModel):
    line: float
    # melhor odd entre as casas nesta linha e a casa que a dá
    over_odds: Optional[float]
    under_odds: Optional[float]
    over_book: Optional[str] = None
    under_book: Optional[str] = None
    offers: list[BookOffer] = []
    movement: Optional[LineMovement] = None
    history: list[LinePoint] = []
    projection: Optional[Projection] = None


class NextGameOut(BaseModel):
    opponent_team: Optional[str]
    opponent_team_id: Optional[int]
    opponent_abbr: Optional[str]
    opponent_image: Optional[str]
    game_date: Optional[str]
    game_datetime: Optional[str] = None   # ISO com hora (para mostrar a hora local)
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
    # market_key -> ranking do próximo adversário contra a posição do jogador
    opponent_dvp: dict[str, DvpInfo]
    fetching: bool


# ── Rankings ─────────────────────────────────────────────────────────────────
class TeamRef(BaseModel):
    id: int
    name: str
    image: Optional[str]
    abbr: str
    conference: Literal["East", "West"]


class StandingRow(BaseModel):
    rank: int
    team: TeamRef
    wins: int
    losses: int
    pct: float
    games_behind: float
    home: str
    away: str
    last10: str
    streak: str


class StandingsResponse(BaseModel):
    season: str
    east: list[StandingRow]
    west: list[StandingRow]


class TeamDefenseRow(BaseModel):
    team: TeamRef
    games: int
    pts: float
    opp_pts: float
    diff: float
    opp_reb: float
    opp_ast: float
    opp_fg3m: float
    # 1 = a equipa que mais concede
    ranks: dict[str, int]


class TeamDefenseResponse(BaseModel):
    season: str
    teams: list[TeamDefenseRow]


class DvpRow(BaseModel):
    team: TeamRef
    games: int
    pts: float
    reb: float
    ast: float
    fg3m: float
    stl: float
    blk: float
    pra: float
    # 1 = a equipa que mais concede a esta posição
    ranks: dict[str, int]


class DvpResponse(BaseModel):
    season: str
    position: Literal["PG", "SG", "SF", "PF", "C", "G", "F"]
    coverage: float
    teams: list[DvpRow]


# ── Alertas no Telegram ─────────────────────────────────────────────────────
class TelegramPrefs(BaseModel):
    bets: bool = True             # aposta corrigida (ganha/perdida/anulada)
    lineups: bool = False         # cinco inicial confirmado (Rotowire)
    prop_injuries: bool = True    # (Premium) jogador com props hoje passou a OUT


class TelegramStatus(BaseModel):
    available: bool               # o bot está configurado no servidor
    linked: bool
    bot_username: Optional[str]
    premium: bool
    prefs: TelegramPrefs


class TelegramLinkResponse(BaseModel):
    url: str


# ── Classificação e ligas ───────────────────────────────────────────────────
class UsernameRequest(BaseModel):
    username: str


class LeaderRow(BaseModel):
    rank: int
    user_id: int
    username: str
    bets: int          # apostas decididas (ganhas + perdidas) no período
    won: int
    profit: float      # € virtuais
    roi: float         # lucro / apostado, em %
    is_me: bool


class LeaderboardResponse(BaseModel):
    period: str
    rows: list[LeaderRow]
    me: Optional[LeaderRow]
    total: int


class LeagueSummary(BaseModel):
    id: int
    name: str
    code: str
    members: int
    is_owner: bool


class LeagueDetail(LeagueSummary):
    period: str
    rows: list[LeaderRow]


class CreateLeagueRequest(BaseModel):
    name: str


class JoinLeagueRequest(BaseModel):
    code: str


# ── Historial das recomendações ─────────────────────────────────────────────
class PickSummary(BaseModel):
    picks: int                    # recomendações decididas (ganhas + perdidas)
    won: int
    hit_rate: float               # 0–1
    units: float                  # lucro em unidades (1 unidade por recomendação)
    roi: float                    # %
    avg_odds: Optional[float]


class PickGroup(PickSummary):
    key: str


class PickOut(BaseModel):
    player_name: str
    team_name: Optional[str]
    opponent: Optional[str]
    stat_label: str
    line: float
    side: str
    hit_rate: float
    odds: Optional[float]
    book: Optional[str]
    result: Optional[str]
    actual: Optional[float]
    game_time: Optional[str]
    projection: Optional[float] = None    # projeção própria quando foi guardada
    ev: Optional[float] = None            # valor esperado do lado guardado
    hit_pick: bool = True                 # entrou pelos 80%+ de acerto


class PickRecordResponse(BaseModel):
    period: str
    kind: str                     # hit / ev / all
    summary: PickSummary
    by_criteria: list[PickGroup]  # 80%+ acerto vs +EV vs ambos (todas as recomendações do período)
    by_market: list[PickGroup]
    by_side: list[PickGroup]
    by_hit_rate: list[PickGroup]
    pending: int
    recent: list[PickOut]
