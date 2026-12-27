import hashlib
from collections import defaultdict
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session
from sqlalchemy import or_
from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel
from database import get_db
from models import Player, PlayerProp, PlayerGameLog, Game
from cache import cache_get, cache_set, cache_delete_pattern
from dependencies import get_current_user, is_premium, require_admin
from services.markets import STAT_MAP
from schemas import BlowoutInfo, BookOffer, DvpInfo, LineMovement, PickRecordResponse, Projection
from services.projection import opponent_factor, project
from services import picks
from services.blowout_props import BlowoutLookup
from services.history_tracking import nba_today
from services.line_movement import line_histories, summarize
from services.rankings import DvpLookup
import logging

logger = logging.getLogger(__name__)

ANALYSIS_CACHE_TTL = 2 * 3600  # 2 horas (fallback — normalmente invalidado pelo scheduler)

router = APIRouter(prefix="/props", tags=["props"])

# Mercados suportados: services/markets.py


class PropAnalysis(BaseModel):
    player_id: int
    player_name: str
    player_image: Optional[str]
    team_id: Optional[int]
    team_name: str
    team_image: Optional[str]
    market_key: str
    stat_label: str
    line: float
    hit_rate: float
    hits: int
    under_hit_rate: float
    under_hits: int
    total_games: int
    player_avg: float
    # melhor odd entre as casas na linha principal, a casa que a dá e a comparação
    over_odds: Optional[float]
    under_odds: Optional[float]
    over_book: Optional[str] = None
    under_book: Optional[str] = None
    offers: List[BookOffer] = []
    # linha de abertura vs agora (None se ainda não mexeu)
    movement: Optional[LineMovement] = None
    # risco de goleada do próximo jogo e minutos do jogador em goleadas
    blowout: Optional[BlowoutInfo] = None
    # projeção própria e probabilidade/valor esperado de cada lado
    projection: Optional[Projection] = None
    # True nas props da amostra grátis (utilizadores sem Premium)
    is_sample: bool = False
    opponent_team: Optional[str] = None
    opponent_team_id: Optional[int] = None
    opponent_image: Optional[str] = None
    game_date: Optional[str] = None
    game_datetime: Optional[str] = None  # full ISO timestamp for timezone-correct filtering
    game_id: Optional[str] = None
    is_home: Optional[bool] = None
    # ranking do adversário contra a posição do jogador neste mercado (1 = mais concede)
    opponent_dvp: Optional[DvpInfo] = None

    class Config:
        from_attributes = True


def _safe_projection(logs, market_key, prop, dvp: DvpLookup, player, opponent_team_id, blowout):
    """A projeção é um extra: se falhar, a prop aparece na mesma."""
    try:
        inputs = dvp.opponent_factor_inputs(player, opponent_team_id, market_key)
        return project(
            logs, STAT_MAP[market_key]["key"], prop.line,
            opp_factor=opponent_factor(*inputs) if inputs else 1.0, blowout=blowout,
            over_odds=prop.over_odds, under_odds=prop.under_odds,
        )
    except Exception:
        logger.warning("Projeção indisponível para %s", market_key, exc_info=True)
        return None


def _safe_dvp(dvp: DvpLookup, player, opponent_team_id, market_key):
    """O ranking por posição é um extra: se falhar, a prop aparece na mesma."""
    try:
        return dvp.for_prop(player, opponent_team_id, market_key)
    except Exception:
        logger.warning("DvP indisponível para %s", market_key, exc_info=True)
        return None


@router.get("/analysis", response_model=List[PropAnalysis])
def get_props_analysis(
    lookback: int = 10,
    team_id: Optional[int] = None,
    db: Session = Depends(get_db),
    request: Request = None,
):
    """
    Retorna todas as props com hit rate calculado.
    lookback: 10, 20, ou 0 (season inteira)
    team_id: filtro opcional por equipa

    Sem Premium: só a amostra grátis do dia (FREE_SAMPLE_SIZE props ao acaso,
    as mesmas para todos durante o dia) e sem a comparação das casas.
    """
    try:
        user = get_current_user(request, db)
    except HTTPException:
        raise HTTPException(status_code=401, detail="Autenticação necessária")

    if is_premium(user):
        return _analysis(db, lookback, team_id)

    sample = free_sample(_analysis(db, lookback, None))
    if team_id is not None:
        sample = [p for p in sample if p.team_id == team_id]
    return sample


FREE_SAMPLE_SIZE = 3


def free_sample(props: List[PropAnalysis], day: Optional[str] = None) -> List[PropAnalysis]:
    """FREE_SAMPLE_SIZE props ao acaso, iguais durante o dia inteiro (dia da NBA).

    Ao acaso de propósito: não dar de graça as de maior taxa de acerto. Cada
    prop tem uma "sorte" fixa no dia (hash do dia + jogador + mercado), por isso
    recarregar a página não mostra outras e a amostra só muda se uma prop sair.
    """
    day = day or nba_today()

    def luck(p: PropAnalysis) -> str:
        return hashlib.sha256(f"{day}:{p.player_id}:{p.market_key}".encode()).hexdigest()

    picked = sorted(props, key=luck)[:FREE_SAMPLE_SIZE]
    return [p.model_copy(update={"is_sample": True, "offers": []}) for p in picked]


def _analysis(db: Session, lookback: int, team_id: Optional[int]) -> List[PropAnalysis]:
    cache_key = f"analysis:{lookback}:{team_id}"
    cached = cache_get(cache_key)
    if cached:
        return [PropAnalysis(**item) for item in cached]

    results = []

    active_props = db.query(PlayerProp).filter(PlayerProp.player_id.isnot(None)).all()
    if not active_props:
        return results

    # Carregar todos os jogadores relevantes de uma vez (evita N queries)
    prop_player_ids = {p.player_id for p in active_props}
    players = db.query(Player).filter(Player.id.in_(prop_player_ids)).all()
    player_map = {p.id: p for p in players}

    # Filtrar por equipa antes de carregar logs
    if team_id is not None:
        active_props = [p for p in active_props if player_map.get(p.player_id) and player_map[p.player_id].team_id == team_id]
    if not active_props:
        return results

    filtered_player_ids = {p.player_id for p in active_props}

    # Carregar todos os game logs relevantes de uma vez (evita N queries)
    logs_query = db.query(PlayerGameLog).filter(
        PlayerGameLog.player_id.in_(filtered_player_ids)
    ).order_by(PlayerGameLog.player_id, PlayerGameLog.game_date.desc())
    all_logs = logs_query.all()

    # Agrupar logs por jogador (já ordenados desc por data)
    logs_by_player: dict[int, list] = defaultdict(list)
    for log in all_logs:
        logs_by_player[log.player_id].append(log)

    # A projeção usa a época toda, independentemente do lookback escolhido
    season_logs_by_player = dict(logs_by_player)

    # Aplicar lookback por jogador em Python (evita subquery complexa)
    if lookback > 0:
        logs_by_player = {pid: logs[:lookback] for pid, logs in logs_by_player.items()}

    # Carregar próximos jogos de todas as equipas de uma vez
    today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    team_ids = {player_map[pid].team_id for pid in filtered_player_ids if player_map.get(pid) and player_map[pid].team_id}
    upcoming_games = db.query(Game).filter(
        or_(Game.home_team_id.in_(team_ids), Game.visitor_team_id.in_(team_ids)),
        Game.game_date >= today_start,
        ~Game.status.ilike("%final%"),
    ).order_by(Game.game_date.asc()).all()

    # Próximo jogo por equipa (já ordenado por data asc, primeiro é o próximo)
    next_game_by_team: dict[int, dict | None] = {}
    for ng in upcoming_games:
        for tid in (ng.home_team_id, ng.visitor_team_id):
            if tid and tid not in next_game_by_team:
                is_home = ng.home_team_id == tid
                opp = ng.visitor_team if is_home else ng.home_team
                next_game_by_team[tid] = {
                    "opponent_team": opp.name if opp else None,
                    "opponent_team_id": opp.id if opp else None,
                    "opponent_image": opp.image if opp else None,
                    "game_date": ng.game_date.strftime("%Y-%m-%d") if ng.game_date else None,
                    "game_datetime": ng.game_date.isoformat() if ng.game_date else None,
                    "game_id": ng.nba_game_id or str(ng.id),
                    "is_home": is_home,
                    "game": ng,
                }

    dvp = DvpLookup(db)
    histories = line_histories(db, filtered_player_ids)
    blowouts = BlowoutLookup(db, filtered_player_ids)
    for prop in active_props:
        market_key = prop.market_key
        if market_key not in STAT_MAP:
            continue

        stat_info = STAT_MAP[market_key]
        stat_key = stat_info["key"]
        stat_label = stat_info["label"]

        player = player_map.get(prop.player_id)
        if not player:
            continue

        game_logs = logs_by_player.get(prop.player_id, [])

        total_stat = 0
        hits = 0
        under_hits = 0
        for log in game_logs:
            stat_value = getattr(log, stat_key, None)
            if stat_value is not None:
                total_stat += stat_value
                if stat_value >= prop.line:
                    hits += 1
                else:
                    under_hits += 1

        total_games = len(game_logs)
        player_avg = total_stat / total_games if total_games > 0 else 0
        hit_rate = hits / total_games if total_games > 0 else 0
        under_hit_rate = under_hits / total_games if total_games > 0 else 0

        ng_data = next_game_by_team.get(player.team_id) if player.team_id else None
        blowout = blowouts.for_player(player.id, ng_data["game"] if ng_data else None)

        results.append(PropAnalysis(
            player_id=player.id,
            player_name=player.name,
            player_image=player.image,
            team_id=player.team_id,
            team_name=player.team.name if player.team else "Unknown",
            team_image=player.team.image if player.team else None,
            market_key=market_key,
            stat_label=stat_label,
            line=prop.line,
            hit_rate=round(hit_rate, 3),
            hits=hits,
            under_hit_rate=round(under_hit_rate, 3),
            under_hits=under_hits,
            total_games=total_games,
            player_avg=round(player_avg, 1),
            over_odds=prop.over_odds,
            under_odds=prop.under_odds,
            over_book=prop.over_book,
            under_book=prop.under_book,
            offers=prop.offers or [],
            movement=summarize(histories.get((prop.player_id, market_key), [])),
            blowout=blowout,
            projection=_safe_projection(
                season_logs_by_player.get(prop.player_id, []), market_key, prop, dvp, player,
                ng_data["opponent_team_id"] if ng_data else None, blowout,
            ),
            opponent_team=ng_data["opponent_team"] if ng_data else None,
            opponent_team_id=ng_data["opponent_team_id"] if ng_data else None,
            opponent_image=ng_data["opponent_image"] if ng_data else None,
            game_date=ng_data["game_date"] if ng_data else None,
            game_datetime=ng_data["game_datetime"] if ng_data else None,
            game_id=ng_data["game_id"] if ng_data else None,
            is_home=ng_data["is_home"] if ng_data else None,
            opponent_dvp=_safe_dvp(dvp, player, ng_data["opponent_team_id"] if ng_data else None, market_key),
        ))

    results.sort(key=lambda x: (-x.hit_rate, x.player_id, x.market_key))
    cache_set(cache_key, [r.model_dump() for r in results], ANALYSIS_CACHE_TTL)
    return results


@router.get("/record", response_model=PickRecordResponse)
def get_pick_record(
    period: str = Query("30d", pattern="^(7d|30d|all)$"),
    kind: str = Query("hit", pattern="^(hit|ev|all)$"),
    db: Session = Depends(get_db),
    request: Request = None,
):
    """Historial das recomendações: taxa de acerto e lucro das props recomendadas (só jogos acabados)."""
    try:
        get_current_user(request, db)
    except HTTPException:
        raise HTTPException(status_code=401, detail="Autenticação necessária")
    return picks.record(db, period, kind)


@router.get("/player/{player_id}")
def get_player_props(player_id: int, db: Session = Depends(get_db)):
    """
    Retorna as props de um jogador pelo ID.
    """
    player = db.query(Player).filter(Player.id == player_id).first()
    if not player:
        raise HTTPException(status_code=404, detail="Player not found")

    # Buscar props pelo player_id OU pelo nome do jogador
    props = db.query(PlayerProp).filter(
        (PlayerProp.player_id == player_id) | (PlayerProp.player_name == player.name)
    ).all()

    # Agrupar por mercado
    grouped_props = {}
    
    # Cache team next game
    next_game = None
    opponent_team = None
    opponent_team_id = None
    game_date = None
    next_game_id = None

    if player.team_id:
        from sqlalchemy import or_
        from models import Game
        now = datetime.now()
        ng = db.query(Game).filter(
            or_(Game.home_team_id == player.team_id, Game.visitor_team_id == player.team_id),
            Game.game_date > now,
            ~Game.status.ilike("%final%"),
        ).order_by(Game.game_date.asc()).first()

        if ng:
            next_game = ng
            next_game_id = ng.nba_game_id or str(ng.id)
            is_home = ng.home_team_id == player.team_id
            opp = ng.visitor_team if is_home else ng.home_team
            opponent_team = opp.name if opp else None
            opponent_team_id = opp.id if opp else None
            game_date = ng.game_date.isoformat() if ng.game_date else None

    for prop in props:
        if prop.market_key not in grouped_props:
            grouped_props[prop.market_key] = []
        
        # Check if outcome already exists (avoid duplicates if any)
        # Using a list of outcomes now instead of a dict?
        # The previous code used a dict with keys?
        # Original:
        # if prop.market_key not in grouped_props:
        #    grouped_props[prop.market_key] = { ... }
        # This structure supports only ONE line/pair per market key.
        # But `props` query returns all outcomes?
        # Typically PlayerProps table has one row per player+market?
        # Wait, primary key is player_name + market_key. So only ONE row per market per player.
        # But `PlayerProp` has `point`, `price`... which implies a single outcome (e.g. Over).
        # Where is Under?
        # In `OddsAPIService`, we save `description=label` (Over/Under). 
        # But PK is player_name + market_key. This means we can only save ONE outcome per market!
        # THIS IS A BUG IN `models.py` or `OddsAPIService`.
        # If I save Over, I overwrite Under? Or it fails?
        # Actually `description` is not in PK.
        # Only `player_name` and `market_key` are PKs.
        # So we can only store one prop per player per market.
        # Usually checking Over is enough for main lines.
        # But the frontend expects Over AND Under?
        # The frontend code I saw:
        # `const overOutcome = outcomes.find(o => o.label === "Over");`
        # `const underOutcome = outcomes.find(o => o.label === "Under");`
        # It expects a list of outcomes.
        
        # But my `get_player_props` returns:
        # grouped_props[prop.market_key] = { "line": ..., "over_odds": ..., "under_odds": ... }
        # It seems `PlayerProp` model has `over_odds` and `under_odds` columns?
        # Let's check `models.py` again.
        
        # YES. `PlayerProp` has `over_odds` and `under_odds`?
        # Checking `models.py` view from earlier...
        # I didn't see `over_odds` in lines 1-100 or 140-160.
        # I checked `PlayerProp` lines 66+.
        # I need to verify `PlayerProp` columns.
        
        # Assuming `PlayerProp` has `over_odds` and `under_odds` based on `get_player_props` code I see in `routers/props.py`:
        # "over_odds": prop.over_odds,
        # "under_odds": prop.under_odds,
        
        # So, the response is NOT a list of outcomes, but a summary object.
        # BUT `PlayerProps.tsx` expects `Record<string, PropOutcome[]>`.
        # `PropOutcome[]` is an array!
        # `get_player_props` returns `grouped_props` where values are Objects, not Arrays.
        # mismatch!
        
        # `PlayerProps.tsx` code:
        # props: Record<string, PropOutcome[]>;
        # ...
        # Object.entries(data.props).map(([marketKey, outcomes]) => ...
        # const overOutcome = outcomes.find(...)
        
        # `routers/props.py` code:
        # grouped_props[prop.market_key] = { "line": ..., "over_odds": ... }
        
        # This confirms a mismatch between Frontend expectation and Backend response.
        # Use needs to be fixed.
        # I should change `get_player_props` to return the structure frontend expects:
        # A list of outcomes for each market.
        
        outcomes = []
        if prop.over_odds:
            outcomes.append({
                "bookmaker": "N/A",
                "label": "Over",
                "point": prop.line,
                "price": prop.over_odds,
                "last_updated": prop.last_updated.isoformat() if prop.last_updated else None,
                "game_id": next_game_id,
                "opponent_team": opponent_team,
                "opponent_team_id": opponent_team_id,
                "game_date": game_date
            })
        if prop.under_odds:
            outcomes.append({
                "bookmaker": "N/A",
                "label": "Under",
                "point": prop.line,
                "price": prop.under_odds,
                "last_updated": prop.last_updated.isoformat() if prop.last_updated else None,
                "game_id": next_game_id,
                "opponent_team": opponent_team,
                "opponent_team_id": opponent_team_id,
                "game_date": game_date
            })
        
        grouped_props[prop.market_key] = outcomes

    return {
        "player_id": player.id,
        "player_name": player.name,
        "team": player.team.name if player.team else None,
        "props": grouped_props
    }


@router.get("/player/name/{player_name}")
def get_player_props_by_name(player_name: str, db: Session = Depends(get_db)):
    """
    Retorna as props de um jogador pelo nome.
    """
    props = db.query(PlayerProp).filter(
        PlayerProp.player_name.ilike(f"%{player_name}%")
    ).all()

    if not props:
        raise HTTPException(status_code=404, detail="No props found for this player")

    # Agrupar por mercado
    grouped_props = {}
    for prop in props:
        if prop.market_key not in grouped_props:
            grouped_props[prop.market_key] = {
                "line": prop.line,
                "over_odds": prop.over_odds,
                "under_odds": prop.under_odds,
                "last_updated": prop.last_updated
            }

    return {
        "player_name": props[0].player_name,
        "player_id": props[0].player_id,
        "props": grouped_props
    }


@router.get("/all")
def get_all_props(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """
    Retorna todas as props disponíveis.
    """
    props = db.query(PlayerProp).offset(skip).limit(limit).all()

    result = []
    for prop in props:
        result.append({
            "player_name": prop.player_name,
            "player_id": prop.player_id,
            "market_key": prop.market_key,
            "line": prop.line,
            "over_odds": prop.over_odds,
            "under_odds": prop.under_odds,
            "last_updated": prop.last_updated
        })

    return result


@router.post("/refresh", dependencies=[Depends(require_admin)])
def refresh_props(db: Session = Depends(get_db)):
    """
    Força a atualização das props (odds e linhas) chamando a API externa.
    Só admin: cada chamada gasta quota da Odds API.
    """
    cache_delete_pattern("analysis:*")
    from services.odds_api import OddsAPIService
    
    service = OddsAPIService(db)
    
    # 1. Buscar eventos (jogos) de hoje/amanhã
    events = service.get_upcoming_nba_events()
    if not events:
        return {"message": "No upcoming NBA events found or error fetching events."}
    
    updated_count = 0
    games_updated = []
    
    # 2. Para cada jogo, buscar e salvar as props
    for event in events:
        game_id = event["id"]
        home_team = event.get("home_team")
        away_team = event.get("away_team")
        
        # Otimização: Se o jogo já começou ou terminou, talvez não queiramos atualizar? 
        # Por enquanto atualizamos tudo.
        
        try:
            service.fetch_and_cache_player_props(game_id)
            updated_count += 1
            games_updated.append(f"{away_team} @ {home_team}")
        except Exception as e:
            logger.warning(f"Error updating game {game_id}: {e}")
            
    return {
        "message": "Props updated successfully",
        "games_found": len(events),
        "games_updated": updated_count,
        "details": games_updated
    }
