"""Rotas de estatísticas de jogadores. Só HTTP/auth: a lógica está em services/."""
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from database import get_db
from dependencies import get_current_user, is_premium
from models import Player
from services import player_analysis, shot_zones
from services.player_history import player_history, update_gamelog_background

router = APIRouter(prefix="/stats", tags=["stats"])


def _require_premium_for_teammate_filter(request: Request, db: Session) -> None:
    """O filtro por colegas é premium."""
    try:
        user = get_current_user(request, db)
        if not is_premium(user):
            raise HTTPException(status_code=403, detail="O filtro por colegas requer plano Premium")
    except HTTPException as e:
        if e.status_code == 403:
            raise
        raise HTTPException(status_code=401, detail="Autenticação necessária para usar filtros avançados")


@router.get("/player/{player_id}/history")
def get_player_history(
    player_id: int,
    background_tasks: BackgroundTasks,
    limit: int = Query(10, ge=1, le=82),
    opponent: Optional[str] = Query(None),
    without_teammate_ids: Optional[list[int]] = Query(None),
    with_teammate_ids: Optional[list[int]] = Query(None),
    db: Session = Depends(get_db),
    request: Request = None,
):
    player = db.query(Player).filter(Player.id == player_id).first()
    if not player:
        raise HTTPException(status_code=404, detail="Player not found")

    if without_teammate_ids or with_teammate_ids:
        _require_premium_for_teammate_filter(request, db)

    # Atualiza os gamelogs em background — nunca bloqueia o pedido
    background_tasks.add_task(update_gamelog_background, player_id)

    return player_history(db, player, limit, opponent, without_teammate_ids, with_teammate_ids)


@router.get("/player/{player_id}/domino-effect")
def get_domino_effect(player_id: int, db: Session = Depends(get_db)):
    """Quando a estrela não joga, como mudam as stats dos colegas?"""
    return player_analysis.domino_effect(db, player_id)


@router.get("/player/{player_id}/rotation-predictor")
def get_rotation_predictor(player_id: int, db: Session = Depends(get_db)):
    """Previsão de minutos para o próximo jogo."""
    return player_analysis.rotation_predictor(db, player_id)


@router.get("/player/{player_id}/blowout-bench")
def get_blowout_bench(player_id: int, db: Session = Depends(get_db)):
    """O jogador perde minutos em blowouts? Quem beneficia?"""
    return player_analysis.blowout_bench(db, player_id)


@router.get("/player/{player_id}/shot-zones")
def get_shot_zones(player_id: int, db: Session = Depends(get_db)):
    return shot_zones.shot_zones(db, player_id)


@router.get("/player/{player_id}/opponent-defensive-zones")
def get_opponent_defensive_zones(player_id: int, db: Session = Depends(get_db)):
    return shot_zones.opponent_defensive_zones(db, player_id)
