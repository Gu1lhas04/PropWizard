import logging
import math
import re
from zoneinfo import ZoneInfo
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from database import get_db, SessionLocal
from models import Bet, BetItem, Game, Wallet, Player, Team, PlayerGameLog, User
from dependencies import get_current_user
from cache import run_once_per
from pydantic import BaseModel, Field, field_validator
from typing import List, Optional
from datetime import datetime, date

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/bets", tags=["Bets"])

# Mapping market_key -> gamelog column (mirrors STAT_MAP from props.py)
MARKET_TO_COLUMN = {
    "player_points": "pts",
    "player_rebounds": "reb",
    "player_assists": "ast",
    "player_threes": "fg3m",
    "player_blocks": "blk",
    "player_steals": "stl",
    "player_points_rebounds_assists": "pts_ast_reb",
    "player_points_assists": "pts_ast",
    "player_points_rebounds": "pts_reb",
    "player_rebounds_assists": "ast_reb",
}

# ---------------------------------------------------------------------------
# Limites de validação das apostas
# ---------------------------------------------------------------------------
MIN_WAGER = 0.01
MAX_WAGER = 100_000.0
MAX_ITEMS_PER_BET = 15
MIN_ODDS = 1.01
MAX_ODDS = 50.0
MAX_LINE = 200.0

NBA_TZ = ZoneInfo("America/New_York")
# Estado pré-jogo da NBA, ex: "7:30 pm ET"
_TIPOFF_RE = re.compile(r"^\s*(\d{1,2}):(\d{2})\s*([ap])m\s*ET", re.IGNORECASE)


# Pydantic Models for Request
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


def _parse_game_date(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _game_has_started(game: Optional[Game], game_date: Optional[datetime], now_et: datetime) -> bool:
    """True se o jogo já começou/acabou (não se pode apostar nele)."""
    today_et = now_et.date()

    if game is not None:
        status = (game.status or "").strip()
        if status.lower().startswith("final"):
            return True

        game_day = game.game_date.date() if game.game_date else None
        if game_day is not None and game_day < today_et:
            return True

        match = _TIPOFF_RE.match(status)
        if match:
            if game_day is not None and game_day > today_et:
                return False
            hour, minute, ampm = int(match.group(1)), int(match.group(2)), match.group(3).lower()
            hour = hour % 12 + (12 if ampm == "p" else 0)
            tipoff = now_et.replace(hour=hour, minute=minute, second=0, microsecond=0)
            return game_day == today_et and now_et >= tipoff

        # Sem hora de início reconhecível (ex: "Q3 5:12", "Halftime") e é hoje → já começou
        if game_day == today_et and status:
            return True
        return False

    # Sem jogo na BD: usar só a data enviada
    if game_date is not None:
        if game_date.tzinfo is not None:
            game_day = game_date.astimezone(NBA_TZ).date()
        else:
            game_day = game_date.date()
        return game_day < today_et
    return False


@router.post("/place")
def place_bet(bet_data: PlaceBetSchema, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    # 1. Validar seleções: sem repetidas, jogadores existem, jogos ainda não começaram
    seen = set()
    for item in bet_data.items:
        key = (item.player_id, item.stat_key)
        if key in seen:
            raise HTTPException(status_code=400, detail="A mesma prop não pode aparecer duas vezes na aposta")
        seen.add(key)

    player_ids = {item.player_id for item in bet_data.items}
    found = {pid for (pid,) in db.query(Player.id).filter(Player.id.in_(player_ids)).all()}
    missing = player_ids - found
    if missing:
        raise HTTPException(status_code=400, detail="Jogador inválido na aposta")

    game_ids = {item.game_id for item in bet_data.items if item.game_id}
    games = {}
    if game_ids:
        games = {g.nba_game_id: g for g in db.query(Game).filter(Game.nba_game_id.in_(game_ids)).all()}

    now_et = datetime.now(NBA_TZ)
    for item in bet_data.items:
        game = games.get(item.game_id) if item.game_id else None
        if _game_has_started(game, _parse_game_date(item.game_date), now_et):
            raise HTTPException(
                status_code=400,
                detail=f"O jogo de {item.player_name} já começou — não é possível apostar",
            )

    # 2. Odds totais (parlay: multiplicar odds)
    total_odds = 1.0
    for item in bet_data.items:
        total_odds *= item.odds
    total_odds = round(total_odds, 4)
    potential_payout = round(bet_data.wager * total_odds, 2)

    # 3. Bloquear a carteira (SELECT ... FOR UPDATE) para evitar apostas em simultâneo
    #    gastarem o mesmo saldo. Tudo é gravado numa única transação.
    wallet = (
        db.query(Wallet)
        .filter(Wallet.user_id == user.id)
        .with_for_update()
        .first()
    )
    if not wallet:
        raise HTTPException(status_code=404, detail="Wallet not found")

    if wallet.balance < bet_data.wager:
        db.rollback()
        raise HTTPException(status_code=400, detail="Insufficient funds")

    try:
        new_bet = Bet(
            user_id=user.id,
            wager_amount=bet_data.wager,
            total_odds=total_odds,
            potential_payout=potential_payout,
            status="PENDING",
        )
        db.add(new_bet)
        db.flush()  # obtém new_bet.id sem fazer commit

        for item in bet_data.items:
            db.add(BetItem(
                bet_id=new_bet.id,
                player_id=item.player_id,
                player_name=item.player_name,
                stat_key=item.stat_key,
                stat_label=item.stat_label,
                line=item.line,
                selection=item.selection,
                odds=item.odds,
                game_date=_parse_game_date(item.game_date),
                opponent_team_id=item.opponent_team_id,
                opponent_team_name=item.opponent_team_name,
                game_id=item.game_id,
            ))

        wallet.balance = round(wallet.balance - bet_data.wager, 2)
        db.commit()
    except Exception:
        db.rollback()
        logger.exception("Erro ao registar aposta do user %s", user.id)
        raise HTTPException(status_code=500, detail="Erro ao registar a aposta")

    return {"message": "Bet placed successfully", "new_balance": wallet.balance, "bet_id": new_bet.id}


@router.get("/history")
def get_bet_history(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    from sqlalchemy.orm import joinedload

    bets = (
        db.query(Bet)
        .filter(Bet.user_id == user.id)
        .options(joinedload(Bet.items))
        .order_by(Bet.created_at.desc())
        .all()
    )

    if not bets:
        return []

    # Bulk-fetch all players (with teams) and opponent teams — eliminates N+1
    all_player_ids = list({item.player_id for bet in bets for item in bet.items})
    all_opp_team_ids = list({item.opponent_team_id for bet in bets for item in bet.items if item.opponent_team_id})

    players: dict = {}
    if all_player_ids:
        players = {
            p.id: p
            for p in db.query(Player).options(joinedload(Player.team)).filter(Player.id.in_(all_player_ids)).all()
        }

    opp_teams: dict = {}
    if all_opp_team_ids:
        opp_teams = {t.id: t for t in db.query(Team).filter(Team.id.in_(all_opp_team_ids)).all()}

    # Bulk-fetch game logs only for items that still need opponent info
    gamelog_map: dict = {}
    items_needing_log = [
        item for bet in bets for item in bet.items
        if not item.opponent_team_name and item.game_date
    ]
    if items_needing_log:
        pids = list({item.player_id for item in items_needing_log})
        for log in db.query(PlayerGameLog).filter(PlayerGameLog.player_id.in_(pids)).all():
            if log.game_date:
                key = (log.player_id, log.game_date.date())
                gamelog_map.setdefault(key, log)

    history = []
    for bet in bets:
        items_data = []
        for item in bet.items:
            player = players.get(item.player_id)

            opponent = item.opponent_team_name
            matchup = None
            if not opponent and item.game_date:
                date_key = item.game_date.date() if hasattr(item.game_date, "date") else item.game_date
                log = gamelog_map.get((item.player_id, date_key))
                if log:
                    opponent = log.opponent_team_abbr
                    matchup = log.matchup

            opp_team = opp_teams.get(item.opponent_team_id) if item.opponent_team_id else None

            items_data.append({
                "player_id": item.player_id,
                "player_name": item.player_name,
                "player_image": player.image if player else None,
                "team_abbr": player.team.name if player and player.team else "N/A",
                "team_image": player.team.image if player and player.team else None,
                "opponent": opponent or "N/A",
                "opponent_image": opp_team.image if opp_team else None,
                "matchup": matchup,
                "stat_key": item.stat_key,
                "stat": item.stat_label,
                "line": item.line,
                "selection": item.selection,
                "odds": item.odds,
                "result": item.result,
                "game_date": item.game_date.isoformat() if item.game_date else None,
                "game_id": item.game_id,
            })

        history.append({
            "id": bet.id,
            "wager": bet.wager_amount,
            "odds": bet.total_odds,
            "payout": bet.potential_payout,
            "status": bet.status,
            "created_at": bet.created_at,
            "items": items_data,
        })
    return history


# ---------------------------------------------------------------------------
# Grading logic (reusable from endpoint and scheduler)
# ---------------------------------------------------------------------------

def grade_pending_bets(db: Session) -> dict:
    """Grade all PENDING bets by comparing bet items against player game logs.

    Returns a summary dict with counts of graded/won/lost bets.
    """
    from sqlalchemy.orm import joinedload

    pending_bets = (
        db.query(Bet)
        .filter(Bet.status == "PENDING")
        .options(joinedload(Bet.items))
        .all()
    )

    if not pending_bets:
        return {"graded": 0, "won": 0, "lost": 0, "still_pending": 0}

    # Collect all game_ids and player_ids that need grading — for bulk pre-fetch
    game_ids_needed: set = set()
    player_ids_for_date: set = set()
    for bet in pending_bets:
        for item in bet.items:
            if item.result is not None or MARKET_TO_COLUMN.get(item.stat_key) is None:
                continue
            if item.game_id:
                game_ids_needed.add(item.game_id)
            elif item.game_date is not None:
                player_ids_for_date.add(item.player_id)

    # Bulk-fetch game logs by game_id
    gamelog_by_game_id: dict = {}
    if game_ids_needed:
        for log in db.query(PlayerGameLog).filter(PlayerGameLog.game_id.in_(game_ids_needed)).all():
            gamelog_by_game_id[(log.player_id, log.game_id)] = log

    # Bulk-fetch game logs for date-based fallback
    gamelog_by_date: dict = {}
    if player_ids_for_date:
        for log in db.query(PlayerGameLog).filter(PlayerGameLog.player_id.in_(player_ids_for_date)).all():
            if log.game_date:
                key = (log.player_id, log.game_date.date())
                gamelog_by_date.setdefault(key, log)

    # Live API fallback — for game_ids with no DB gamelog, try NBA Live boxscore
    # This covers bets from finished games where the gamelog refresh failed (rate limit, etc.)
    live_stats_by_player_game: dict = {}
    games_needing_live: set = set()
    for bet in pending_bets:
        for item in bet.items:
            if item.result is not None or MARKET_TO_COLUMN.get(item.stat_key) is None:
                continue
            if item.game_id and gamelog_by_game_id.get((item.player_id, item.game_id)) is None:
                games_needing_live.add(item.game_id)

    if games_needing_live:
        try:
            from clients import nba_live
            for game_id in games_needing_live:
                try:
                    data = nba_live.get_boxscore(game_id)  # cache Redis
                    game_info = data.get("game", {})
                    game_status = game_info.get("gameStatus", 1)
                    # Grade on Final (3) OR on live games (2) where an OVER can already
                    # be locked in — basketball stats never decrease, so if a player
                    # exceeded the line during the game the OVER bet is already won.
                    if game_status == 1:
                        continue  # not started yet
                    for team_key in ("homeTeam", "awayTeam"):
                        for p in game_info.get(team_key, {}).get("players", []):
                            person_id = p.get("personId")
                            if person_id is None:
                                continue
                            live_stats_by_player_game[(person_id, game_id)] = {
                                **_extract_live_stats(p.get("statistics", {})),
                                "game_status": game_status,
                            }
                except Exception:
                    logger.warning("Live boxscore fallback failed for game %s", game_id)
        except ImportError:
            logger.warning("nba_api live module not available for grading fallback")

    # Bulk-fetch wallets for all users with pending bets
    user_ids = list({bet.user_id for bet in pending_bets})
    wallets: dict = {w.user_id: w for w in db.query(Wallet).filter(Wallet.user_id.in_(user_ids)).all()}

    graded = 0
    won = 0
    lost = 0

    for bet in pending_bets:
        all_graded = True
        any_lost = False

        for item in bet.items:
            # Skip items already graded from a previous run
            if item.result is not None:
                if item.result == "LOST":
                    any_lost = True
                continue

            # Resolve gamelog column from market_key stored in stat_key
            stat_column = MARKET_TO_COLUMN.get(item.stat_key)
            if stat_column is None:
                all_graded = False
                continue

            # Find matching game log from pre-fetched data
            gamelog = None
            if item.game_id:
                gamelog = gamelog_by_game_id.get((item.player_id, item.game_id))
            elif item.game_date is not None:
                date_key = item.game_date.date() if hasattr(item.game_date, "date") else item.game_date
                gamelog = gamelog_by_date.get((item.player_id, date_key))
            else:
                all_graded = False
                continue

            if gamelog is None:
                # Fallback: try live boxscore data
                live_stats = live_stats_by_player_game.get((item.player_id, item.game_id)) if item.game_id else None
                if live_stats is None:
                    all_graded = False
                    continue

                live_game_status = live_stats.get("game_status", 3)
                minutes_played = live_stats.get("minutes_played", 0)

                if minutes_played == 0 and live_game_status == 3:
                    item.result = "VOID"
                    continue

                stat_value = live_stats.get(stat_column)
                if stat_value is None:
                    all_graded = False
                    continue

                if item.selection == "OVER":
                    if stat_value > item.line:
                        # OVER already exceeded — locked in regardless of game status
                        item.result = "WON"
                    elif live_game_status == 3:
                        item.result = "LOST"
                    else:
                        # Still live, player hasn't reached line yet — wait
                        all_graded = False
                        continue
                elif item.selection == "UNDER":
                    if live_game_status != 3:
                        # Must wait for Final on UNDER — player could still score more
                        all_graded = False
                        continue
                    item.result = "WON" if stat_value < item.line else "LOST"
                else:
                    all_graded = False
                    continue

                if item.result == "LOST":
                    any_lost = True
                continue

            # DNP check — player didn't play, void the leg
            if gamelog.min is None or gamelog.min == 0:
                item.result = "VOID"
                continue  # neutral: doesn't affect any_lost or all_graded

            stat_value = getattr(gamelog, stat_column, None)
            if stat_value is None:
                all_graded = False
                continue

            # Compare stat vs line
            if item.selection == "OVER":
                item.result = "WON" if stat_value > item.line else "LOST"
            elif item.selection == "UNDER":
                item.result = "WON" if stat_value < item.line else "LOST"
            else:
                all_graded = False
                continue

            if item.result == "LOST":
                any_lost = True

        # Determine overall bet outcome
        # Use an atomic UPDATE with status='PENDING' guard to prevent double payout
        # from concurrent grade calls (race condition protection).
        from sqlalchemy import text as sa_text

        if any_lost:
            rows = db.execute(
                sa_text("UPDATE bets SET status='LOST' WHERE id=:id AND status='PENDING'"),
                {"id": bet.id},
            ).rowcount
            if rows:
                graded += 1
                lost += 1
        elif all_graded:
            active_items = [i for i in bet.items if i.result != "VOID"]
            if not active_items:
                rows = db.execute(
                    sa_text("UPDATE bets SET status='CANCELLED' WHERE id=:id AND status='PENDING'"),
                    {"id": bet.id},
                ).rowcount
                if rows:
                    graded += 1
                    wallet = wallets.get(bet.user_id)
                    if wallet:
                        wallet.balance += bet.wager_amount
            else:
                adjusted_odds = 1.0
                for i in active_items:
                    adjusted_odds *= i.odds
                adjusted_payout = bet.wager_amount * adjusted_odds
                rows = db.execute(
                    sa_text("UPDATE bets SET status='WON' WHERE id=:id AND status='PENDING'"),
                    {"id": bet.id},
                ).rowcount
                if rows:
                    graded += 1
                    won += 1
                    wallet = wallets.get(bet.user_id)
                    if wallet:
                        wallet.balance += adjusted_payout
        # else: stays PENDING (some items still unresolved)

    db.commit()

    return {"graded": graded, "won": won, "lost": lost, "still_pending": len(pending_bets) - graded}


GRADE_THROTTLE_SECONDS = 30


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
    """Cancela uma aposta PENDING do próprio utilizador e devolve o valor.

    Só é possível antes de qualquer um dos jogos da aposta começar.
    """
    bet = db.query(Bet).filter(Bet.id == bet_id, Bet.user_id == user.id).first()
    if not bet:
        raise HTTPException(status_code=404, detail="Bet not found")
    if bet.status != "PENDING":
        raise HTTPException(status_code=400, detail=f"Cannot cancel a bet with status {bet.status}")

    game_ids = {item.game_id for item in bet.items if item.game_id}
    games = {g.nba_game_id: g for g in db.query(Game).filter(Game.nba_game_id.in_(game_ids)).all()} if game_ids else {}
    now_et = datetime.now(NBA_TZ)
    for item in bet.items:
        game = games.get(item.game_id) if item.game_id else None
        if _game_has_started(game, item.game_date, now_et):
            raise HTTPException(status_code=400, detail="Não é possível cancelar: um dos jogos já começou")

    # Refund wager
    wallet = db.query(Wallet).filter(Wallet.user_id == bet.user_id).first()
    if wallet:
        wallet.balance += bet.wager_amount

    bet.status = "CANCELLED"
    db.commit()

    return {
        "message": "Bet cancelled",
        "bet_id": bet.id,
        "refunded": bet.wager_amount,
        "new_balance": wallet.balance if wallet else None,
    }


def _refresh_gamelogs_for_pending_bets(db: Session):
    """Fetch fresh NBA game logs for all players with ungraded pending bet items."""
    from services.nba_stats import NBAStatsService

    now = datetime.now()
    pending_bets = db.query(Bet).filter(Bet.status == "PENDING").all()
    player_ids_to_refresh = set()
    for bet in pending_bets:
        for item in bet.items:
            if item.result is None and item.game_date and item.game_date <= now:
                player_ids_to_refresh.add(item.player_id)

    if not player_ids_to_refresh:
        return

    stats_service = NBAStatsService(db)
    for player_id in player_ids_to_refresh:
        try:
            stats_service.update_player_gamelog(player_id, force=True)
            logger.info("Refreshed gamelog for player %s", player_id)
        except Exception:
            logger.warning("Failed to refresh gamelog for player %s", player_id)


def run_grading_job():
    """Standalone function called by the background scheduler."""
    db = SessionLocal()
    try:
        _refresh_gamelogs_for_pending_bets(db)
        summary = grade_pending_bets(db)
        logger.info("Scheduled grading complete: %s", summary)
    except Exception:
        logger.exception("Error during scheduled grading")
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Live stats for pending bets (notification polling)
# ---------------------------------------------------------------------------

MAX_LIVE_GAMES = 15
MAX_LIVE_PLAYERS = 60

# Map stat_key (market_key) to the live boxscore field names
LIVE_STAT_FIELDS = {
    "player_points": "points",
    "player_rebounds": "reboundsTotal",
    "player_assists": "assists",
    "player_threes": "threePointersMade",
    "player_blocks": "blocks",
    "player_steals": "steals",
}


def _extract_live_stats(stats: dict) -> dict:
    """Extract relevant stats from a live boxscore player statistics dict."""
    pts = stats.get("points", 0)
    reb = stats.get("reboundsTotal", 0)
    ast = stats.get("assists", 0)
    stl = stats.get("steals", 0)
    blk = stats.get("blocks", 0)
    fg3m = stats.get("threePointersMade", 0)

    # Parse minutesCalculated (ISO 8601 duration "PT36M20.00S") → float minutes
    import re as _re
    minutes_raw = stats.get("minutesCalculated", "PT0M0.00S")
    _m = _re.search(r"PT(\d+)M", minutes_raw or "")
    minutes_played = float(_m.group(1)) if _m else 0.0

    return {
        "pts": pts,
        "reb": reb,
        "ast": ast,
        "stl": stl,
        "blk": blk,
        "fg3m": fg3m,
        "pts_ast": pts + ast,
        "pts_reb": pts + reb,
        "ast_reb": ast + reb,
        "pts_ast_reb": pts + ast + reb,
        "minutes_played": minutes_played,
    }


@router.get("/live-stats")
def get_live_stats(
    player_ids: str = Query(..., description="Comma-separated player IDs"),
    game_ids: str = Query(..., description="Comma-separated NBA game IDs"),
):
    """Return live boxscore stats for given players in given games."""
    from clients import nba_live

    try:
        pid_set = {int(p) for p in player_ids.split(",") if p.strip()}
    except ValueError:
        raise HTTPException(status_code=400, detail="player_ids inválidos")
    gid_list = [g.strip() for g in game_ids.split(",") if g.strip()]
    if any(not nba_live.is_valid_game_id(g) for g in gid_list):
        raise HTTPException(status_code=400, detail="game_ids inválidos")
    if len(set(gid_list)) > MAX_LIVE_GAMES or len(pid_set) > MAX_LIVE_PLAYERS:
        raise HTTPException(status_code=400, detail="Demasiados jogos ou jogadores no pedido")

    result: dict = {}

    for gid in set(gid_list):
        try:
            data = nba_live.get_boxscore(gid)  # cache Redis
            game_info = data.get("game", {})
            game_status = game_info.get("gameStatus", 1)

            for team_key in ("homeTeam", "awayTeam"):
                team_data = game_info.get(team_key, {})
                for p in team_data.get("players", []):
                    person_id = p.get("personId")
                    if person_id in pid_set:
                        stats = p.get("statistics", {})
                        result[str(person_id)] = {
                            **_extract_live_stats(stats),
                            "game_id": gid,
                            "game_status": game_status,
                            "period": game_info.get("period", 0),
                            "clock": game_info.get("gameClock", ""),
                            "player_name": f"{p.get('firstName', '')} {p.get('familyName', '')}".strip(),
                        }
        except ValueError as e:
            # NBA Live API returns empty body for games not yet started — not a real error
            logger.debug("Boxscore not available for game %s (not started?): %s", gid, e)
            continue
        except Exception as e:
            logger.warning("Failed to fetch boxscore for game %s: %s", gid, e)
            continue

    return result
