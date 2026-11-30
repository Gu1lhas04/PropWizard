"""Histórico de linhas das props e de estados dos jogadores.

Objetivo: daqui a umas semanas conseguir responder "quanto tempo demoram as
linhas a mexer depois de um jogador passar a OUT?" e "o OVER dos colegas bate
mais vezes do que devia?". Só se grava quando há mudança.
"""
import logging
from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy import func
from sqlalchemy.orm import Session

from models import Player, PlayerProp, PlayerStatusHistory, PropLineHistory

logger = logging.getLogger(__name__)

NBA_TZ = ZoneInfo("America/New_York")
DETAILED_POSITIONS = {"PG", "SG", "SF", "PF", "C"}


def record_prop_lines(db: Session) -> int:
    """Grava as props cuja linha/odds mudaram desde a última vez. Devolve quantas."""
    latest_ids = (
        db.query(func.max(PropLineHistory.id))
        .group_by(PropLineHistory.player_name, PropLineHistory.market_key)
        .subquery()
    )
    latest = {
        (h.player_name, h.market_key): (h.line, h.over_odds, h.under_odds)
        for h in db.query(PropLineHistory).filter(PropLineHistory.id.in_(latest_ids)).all()
    }
    added = 0
    for prop in db.query(PlayerProp).all():
        current = (prop.line, prop.over_odds, prop.under_odds)
        if latest.get((prop.player_name, prop.market_key)) == current:
            continue
        db.add(PropLineHistory(
            player_name=prop.player_name, player_id=prop.player_id, market_key=prop.market_key,
            line=prop.line, over_odds=prop.over_odds, under_odds=prop.under_odds,
        ))
        added += 1
    db.commit()
    return added


def nba_today() -> str:
    return datetime.now(NBA_TZ).date().isoformat()


def record_player_statuses(db: Session, lineups: dict, game_date: str | None = None) -> int:
    """Grava os jogadores cujo estado mudou hoje (ex: questionable -> out). Devolve quantos."""
    game_date = game_date or nba_today()
    latest_ids = (
        db.query(func.max(PlayerStatusHistory.id))
        .filter(PlayerStatusHistory.game_date == game_date)
        .group_by(PlayerStatusHistory.player_name)
        .subquery()
    )
    latest = {
        h.player_name: (h.status, h.play_percentage)
        for h in db.query(PlayerStatusHistory).filter(PlayerStatusHistory.id.in_(latest_ids)).all()
    }
    players_by_name = {p.name.lower(): p for p in db.query(Player).all() if p.name}

    added = 0
    for game in (lineups or {}).get("games", []):
        for side in ("away", "home"):
            team = game.get(f"{side}_team")
            for p in game.get(f"{side}_players") or []:
                name = (p.get("name") or "").strip()
                status = p.get("status")
                if not name or not status:
                    continue
                db_player = players_by_name.get(name.lower())
                # Posição detalhada (PG/SG/SF/PF/C) — a NBA só dá Guard/Forward/Center
                position = (p.get("position") or "").strip().upper()
                if db_player and position in DETAILED_POSITIONS and db_player.position_detail != position:
                    db_player.position_detail = position
                current = (status, p.get("play_percentage"))
                if latest.get(name) == current:
                    continue
                db.add(PlayerStatusHistory(
                    player_name=name, player_id=db_player.id if db_player else None, team=team,
                    game_date=game_date, status=status, play_percentage=p.get("play_percentage"),
                    is_starter=p.get("is_starter"),
                ))
                latest[name] = current
                added += 1
    db.commit()
    return added


def history_stats(db: Session) -> dict:
    """Resumo para o /admin: quanto já se recolheu."""
    def summary(model, time_col):
        total = db.query(func.count(model.id)).scalar() or 0
        last = db.query(func.max(time_col)).scalar()
        return {"total": total, "last": last.isoformat() if last else None}

    outs_today = (
        db.query(func.count(PlayerStatusHistory.id))
        .filter(PlayerStatusHistory.game_date == nba_today(), PlayerStatusHistory.status == "out")
        .scalar() or 0
    )
    return {
        "prop_lines": summary(PropLineHistory, PropLineHistory.captured_at),
        "player_statuses": summary(PlayerStatusHistory, PlayerStatusHistory.observed_at),
        "outs_today": outs_today,
    }
