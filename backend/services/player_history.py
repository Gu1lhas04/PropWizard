"""Histórico de jogos de um jogador + contexto (props, próximo jogo, tracking)."""
import concurrent.futures
from datetime import datetime
from typing import Optional

from sqlalchemy import or_
from sqlalchemy.orm import Session

from database import SessionLocal
from models import Game, Player, PlayerGameLog, PlayerProp
from services.nba_stats import NBAStatsService
from services.tracking_stats import TrackingStatsService

# Conjunto de player_ids com update em curso neste processo — evita tasks duplicadas
_fetching_in_progress: set[int] = set()


def update_gamelog_background(player_id: int):
    """Runs update_player_gamelog in a background task with its own DB session.
    Ignora se já houver um task em curso para este jogador.
    """
    if player_id in _fetching_in_progress:
        return
    _fetching_in_progress.add(player_id)
    db = SessionLocal()
    try:
        NBAStatsService(db).update_player_gamelog(player_id)
    finally:
        db.close()
        _fetching_in_progress.discard(player_id)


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

    has_logs = db.query(PlayerGameLog).filter(PlayerGameLog.player_id == player_id).first()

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
    for prop in props:
        prop_lines[prop.market_key] = {
            "line": prop.line,
            "over_odds": prop.over_odds,
            "under_odds": prop.under_odds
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
                "game_id": ng.nba_game_id or str(ng.id),
                "is_home": is_home,
            }

    # Fetch Tracking Stats com timeout de 1s — não bloqueia se a NBA API estiver lenta
    tracking_stats = {}
    executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)
    try:
        future = executor.submit(TrackingStatsService().get_player_tracking_stats, player_id)
        tracking_stats = future.result(timeout=1)
    except Exception:
        future.cancel()
    finally:
        executor.shutdown(wait=False)

    return {
        "player_name": player.name,
        "history": history,
        "prop_lines": prop_lines,
        "opponents": opponents,
        "next_game": next_game_data,
        "tracking_stats": tracking_stats,
        "fetching": not has_logs,
    }
