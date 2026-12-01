"""Histórico de jogos de um jogador + contexto (props, próximo jogo, tracking)."""
from datetime import datetime
from typing import Optional

from sqlalchemy import or_
from sqlalchemy.orm import Session

import nba_requests
from cache import cache_get
from models import Game, Player, PlayerGameLog, PlayerProp
from services.nba_stats import NBAStatsService
from services.line_movement import line_histories, summarize
from services.rankings import MARKET_TO_DVP, DvpLookup
from services.tracking_stats import TrackingStatsService

def request_gamelog_update(player_id: int) -> None:
    """Pede ao worker para atualizar os gamelogs do jogador (a API não vai à NBA)."""
    nba_requests.request("player_gamelog", dedupe_seconds=20, player_id=player_id)


def player_history(
    db: Session,
    player: Player,
    limit: int = 10,
    opponent: Optional[str] = None,
    without_teammate_ids: Optional[list[int]] = None,
    with_teammate_ids: Optional[list[int]] = None,
) -> dict:
    player_id = player.id
    service = NBAStatsService(db)


    # Retorna histórico com filtros
    history = service.get_player_history(
        player_id,
        limit=limit,
        opponent=opponent,
        without_teammate_ids=without_teammate_ids,
        with_teammate_ids=with_teammate_ids,
    )

    # Lista de equipas adversárias (para o filtro no frontend)
    all_opponents = (
        db.query(PlayerGameLog.opponent_team_abbr)
        .filter(
            PlayerGameLog.player_id == player_id,
            PlayerGameLog.opponent_team_abbr.isnot(None),
        )
        .distinct()
        .all()
    )
    opponents = sorted([r[0] for r in all_opponents])

    # Get current prop lines for this player (by player_id or player_name)
    props = db.query(PlayerProp).filter(
        (PlayerProp.player_id == player_id) | (PlayerProp.player_name == player.name)
    ).all()

    # Converter para dicionário por mercado
    prop_lines = {}
    histories = line_histories(db, {player.id})
    for prop in props:
        if prop.line is None:  # prop sem linha não serve para comparar
            continue
        prop_lines[prop.market_key] = {
            "line": prop.line,
            "over_odds": prop.over_odds,
            "under_odds": prop.under_odds,
            "over_book": prop.over_book,
            "under_book": prop.under_book,
            "offers": prop.offers or [],
            "movement": summarize(histories.get((player.id, prop.market_key), [])),
            "history": histories.get((player.id, prop.market_key), []),
        }

    # Next game info
    next_game_data = None
    if player.team_id:
        now = datetime.now()
        ng = db.query(Game).filter(
            or_(Game.home_team_id == player.team_id, Game.visitor_team_id == player.team_id),
            Game.game_date > now,
            ~Game.status.ilike("%final%"),
        ).order_by(Game.game_date.asc()).first()
        if ng:
            is_home = ng.home_team_id == player.team_id
            opp = ng.visitor_team if is_home else ng.home_team
            # Resolve NBA abbreviation via static list (no API call)
            opp_abbr = None
            if opp:
                from nba_api.stats.static import teams as _nba_teams_static
                for t in _nba_teams_static.get_teams():
                    if (t["full_name"].lower() == opp.name.lower()
                            or t["nickname"].lower() in opp.name.lower()):
                        opp_abbr = t["abbreviation"]
                        break
            next_game_data = {
                "opponent_team": opp.name if opp else None,
                "opponent_team_id": opp.id if opp else None,
                "opponent_abbr": opp_abbr,
                "opponent_image": opp.image if opp else None,
                "game_date": ng.game_date.strftime("%Y-%m-%d") if ng.game_date else None,
                "game_datetime": ng.game_date.isoformat() if ng.game_date else None,
                "game_id": ng.nba_game_id or str(ng.id),
                "is_home": is_home,
            }

    # Ranking do próximo adversário contra a posição do jogador, por mercado
    opponent_dvp = {}
    if next_game_data and next_game_data.get("opponent_team_id"):
        try:
            lookup = DvpLookup(db)
            for market in MARKET_TO_DVP:
                info = lookup.for_prop(player, next_game_data["opponent_team_id"], market)
                if info:
                    opponent_dvp[market] = info
        except Exception:
            opponent_dvp = {}

    # Tracking stats: lidas do Redis (o worker atualiza-as a cada 4h)
    try:
        tracking_stats = TrackingStatsService().get_player_tracking_stats(player_id)
    except Exception:
        tracking_stats = {}

    return {
        "player_name": player.name,
        "history": history,
        "prop_lines": prop_lines,
        "opponents": opponents,
        "next_game": next_game_data,
        "tracking_stats": tracking_stats,
        "opponent_dvp": opponent_dvp,
        # a carregar = o worker ainda não trouxe a época completa. Pode já haver alguns
        # jogos (do resumo diário de resultados) — o frontend mostra-os e volta a pedir.
        # Um jogador que não jogou esta época deixa de estar "a carregar" quando o worker confirma.
        "fetching": not cache_get(f"gamelog_updated:{player_id}"),
    }
