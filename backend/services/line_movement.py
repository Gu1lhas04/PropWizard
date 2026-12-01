"""Movimento das linhas das props (a partir de `prop_line_history`).

O histórico grava uma linha nova sempre que a linha ou as odds de uma prop
mudam. Aqui só interessa o mercado do próximo jogo: os registos desde a manhã
seguinte ao último jogo do jogador (as casas só abrem as props do jogo
seguinte depois disso), no máximo dos últimos MAX_DAYS dias.
"""
from collections import defaultdict
from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from sqlalchemy import func
from sqlalchemy.orm import Session

from models import PlayerGameLog, PropLineHistory

NBA_TZ = ZoneInfo("America/New_York")
MAX_DAYS = 4
MARKET_OPENS_AT = time(6, 0)  # ET, na manhã a seguir ao último jogo


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _cutoffs(db: Session, player_ids: set[int], now: datetime) -> dict[int, datetime]:
    floor = now - timedelta(days=MAX_DAYS)
    last_games = dict(
        db.query(PlayerGameLog.player_id, func.max(PlayerGameLog.game_date))
        .filter(PlayerGameLog.player_id.in_(player_ids))
        .group_by(PlayerGameLog.player_id)
        .all()
    )
    cutoffs = {}
    for pid in player_ids:
        last = last_games.get(pid)
        cut = floor
        if last is not None:
            opens = datetime.combine(last.date() + timedelta(days=1), MARKET_OPENS_AT, tzinfo=NBA_TZ)
            cut = max(cut, opens)
        cutoffs[pid] = cut
    return cutoffs


def line_histories(db: Session, player_ids: set[int], now: datetime | None = None) -> dict[tuple[int, str], list[dict]]:
    """(player_id, market_key) -> pontos [{"at", "line", "over_odds", "under_odds"}] por ordem."""
    if not player_ids:
        return {}
    now = now or datetime.now(timezone.utc)
    cutoffs = _cutoffs(db, player_ids, now)
    rows = (
        db.query(PropLineHistory)
        .filter(
            PropLineHistory.player_id.in_(player_ids),
            PropLineHistory.captured_at >= min(cutoffs.values()),
        )
        .order_by(PropLineHistory.captured_at, PropLineHistory.id)
        .all()
    )
    out: dict[tuple[int, str], list[dict]] = defaultdict(list)
    for h in rows:
        at = _aware(h.captured_at)
        if at < cutoffs[h.player_id]:
            continue
        out[(h.player_id, h.market_key)].append({
            "at": at.isoformat(),
            "line": h.line,
            "over_odds": h.over_odds,
            "under_odds": h.under_odds,
        })
    return dict(out)


def summarize(points: list[dict]) -> dict | None:
    """Abertura vs agora. None se a prop ainda não mexeu (ou só há um registo)."""
    if len(points) < 2:
        return None
    first, last = points[0], points[-1]
    if first["line"] is None or last["line"] is None:
        return None
    return {
        "open_line": first["line"],
        "open_over_odds": first["over_odds"],
        "open_under_odds": first["under_odds"],
        "opened_at": first["at"],
        "line_change": round(last["line"] - first["line"], 1),
        "changes": len(points) - 1,
    }
