"""Historial das recomendações: as props que a análise recomenda acertam mesmo?

1. snapshot_picks (worker, de 30 em 30 min): guarda as props com taxa de
   acerto >= 80% nos últimos 10 jogos (o mesmo critério da página de Props)
   e as que têm valor esperado >= 3% segundo a projeção própria (o selo +EV),
   com a linha, a melhor odd, a projeção e o EV desse momento. Assim dá para
   comparar os dois critérios. Só jogos que ainda não começaram; cada (jogo,
   jogador, mercado) é guardado uma vez — a primeira vez que aparece, que é o
   que quem a viu podia apostar.
2. grade_picks (worker, com a correção das apostas): depois do jogo, compara
   com o game log (WON / LOST / PUSH; VOID se o jogador não jogou).
3. record: taxa de acerto e lucro em unidades (1 unidade por recomendação à
   odd guardada), por período, mercado e lado.
"""
import logging
from collections import defaultdict
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from models import Game, PlayerGameLog, PropPick
from services.errors import ServiceError
from services.markets import MARKET_TO_COLUMN

logger = logging.getLogger(__name__)

MIN_HIT_RATE = 0.8
MIN_EV = 0.03            # o mesmo limite do selo +EV no frontend
KINDS = ("hit", "ev", "all")
MIN_GAMES = 5
LOOKBACK = 10
VOID_AFTER = timedelta(hours=36)    # jogo acabado e sem game log: o jogador não jogou
PERIODS = {"7d": 7, "30d": 30, "all": None}


def _aware(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def snapshot_picks(db: Session, now: datetime | None = None) -> int:
    """Guarda as recomendações novas. Devolve quantas."""
    from routers.props import _analysis   # a mesma análise que a página mostra

    now = now or datetime.now(timezone.utc)
    existing = {
        (g, p, m) for g, p, m in db.query(PropPick.game_id, PropPick.player_id, PropPick.market_key)
        .filter(PropPick.result.is_(None))
    }
    added = 0
    for prop in _analysis(db, LOOKBACK, None):
        if not prop.game_id or not prop.game_datetime or prop.total_games < MIN_GAMES:
            continue
        game_time = _aware(datetime.fromisoformat(prop.game_datetime))
        if game_time <= now:
            continue
        hit_over = prop.hit_rate >= prop.under_hit_rate
        is_hit = max(prop.hit_rate, prop.under_hit_rate) >= MIN_HIT_RATE
        proj = prop.projection
        ev_over = proj.ev_over if proj and proj.ev_over is not None else -1.0
        ev_under = proj.ev_under if proj and proj.ev_under is not None else -1.0
        is_ev = max(ev_over, ev_under) >= MIN_EV
        if not (is_hit or is_ev):
            continue
        # o lado é o da taxa de acerto; nas que só entram pelo EV, o lado com valor
        over = hit_over if is_hit else ev_over >= ev_under
        key = (prop.game_id, prop.player_id, prop.market_key)
        if key in existing or db.query(PropPick.id).filter_by(
            game_id=prop.game_id, player_id=prop.player_id, market_key=prop.market_key
        ).first():
            continue
        db.add(PropPick(
            game_id=prop.game_id, game_time=game_time, player_id=prop.player_id, player_name=prop.player_name,
            team_name=prop.team_name, opponent=prop.opponent_team, market_key=prop.market_key,
            stat_label=prop.stat_label, line=prop.line, side="OVER" if over else "UNDER",
            hit_rate=prop.hit_rate if over else prop.under_hit_rate,
            odds=prop.over_odds if over else prop.under_odds, book=prop.over_book if over else prop.under_book,
            hit_pick=is_hit,
            projection=proj.value if proj else None,
            p_win=(proj.p_over if over else proj.p_under) if proj else None,
            ev=(ev_over if over else ev_under) if proj and (ev_over > -1 or ev_under > -1) else None,
        ))
        existing.add(key)
        added += 1
    db.commit()
    return added


def grade_picks(db: Session, now: datetime | None = None) -> int:
    """Corrige as recomendações cujo jogo já acabou. Devolve quantas."""
    now = now or datetime.now(timezone.utc)
    pending = db.query(PropPick).filter(PropPick.result.is_(None)).all()
    if not pending:
        return 0
    games = {g.nba_game_id: g for g in db.query(Game).filter(Game.nba_game_id.in_({p.game_id for p in pending}))}
    graded = 0
    for pick in pending:
        game = games.get(pick.game_id)
        if game is None or "final" not in (game.status or "").lower():
            continue
        log = db.query(PlayerGameLog).filter_by(player_id=pick.player_id, game_id=pick.game_id).first()
        if log is None or not log.min:
            started = _aware(game.game_date) or _aware(pick.game_time)
            if log is None and started and now - started < VOID_AFTER:
                continue                      # o game log ainda pode chegar
            pick.result, pick.actual = "VOID", None
        else:
            actual = getattr(log, MARKET_TO_COLUMN.get(pick.market_key, ""), None)
            if actual is None:
                pick.result = "VOID"
            else:
                pick.actual = float(actual)
                if actual == pick.line:
                    pick.result = "PUSH"
                else:
                    over_hit = actual > pick.line
                    pick.result = "WON" if over_hit == (pick.side == "OVER") else "LOST"
        pick.graded_at = now
        graded += 1
    db.commit()
    return graded


def _units(pick: PropPick) -> float | None:
    if pick.odds is None:
        return None
    return pick.odds - 1 if pick.result == "WON" else -1.0


def _summary(picks: list[PropPick]) -> dict:
    decided = [p for p in picks if p.result in ("WON", "LOST")]
    won = sum(p.result == "WON" for p in decided)
    priced = [p for p in decided if p.odds is not None]
    units = sum(_units(p) for p in priced)
    return {
        "picks": len(decided),
        "won": won,
        "hit_rate": round(won / len(decided), 3) if decided else 0.0,
        "units": round(units, 2),
        "roi": round(units / len(priced) * 100, 1) if priced else 0.0,
        "avg_odds": round(sum(p.odds for p in priced) / len(priced), 2) if priced else None,
    }


def _is_ev(p: PropPick) -> bool:
    return p.ev is not None and p.ev >= MIN_EV


def _criteria(p: PropPick) -> str:
    if p.hit_pick and _is_ev(p):
        return "80%+ e +EV"
    return "+EV" if _is_ev(p) else "80%+ acerto"


def record(db: Session, period: str, kind: str = "hit") -> dict:
    """kind: hit (as de 80%+, o que a página de Props recomenda), ev (as +EV) ou all."""
    if period not in PERIODS:
        raise ServiceError("Período inválido (7d, 30d ou all)", 400)
    if kind not in KINDS:
        raise ServiceError("Critério inválido (hit, ev ou all)", 400)
    q = db.query(PropPick).filter(PropPick.result.isnot(None))
    if PERIODS[period]:
        q = q.filter(PropPick.game_time >= datetime.now(timezone.utc) - timedelta(days=PERIODS[period]))
    everything = q.order_by(PropPick.game_time.desc(), PropPick.id.desc()).all()
    picks = [p for p in everything if kind == "all" or (kind == "hit" and p.hit_pick) or (kind == "ev" and _is_ev(p))]

    def grouped(key, source=None) -> list[dict]:
        groups: dict[str, list] = defaultdict(list)
        for p in (picks if source is None else source):
            groups[key(p)].append(p)
        rows = [{"key": k, **_summary(v)} for k, v in groups.items()]
        return sorted((r for r in rows if r["picks"]), key=lambda r: -r["picks"])

    def bucket(p: PropPick) -> str:
        if p.hit_rate >= 0.9:
            return "90–100%"
        return "80–89%" if p.hit_rate >= MIN_HIT_RATE else "< 80%"

    return {
        "period": period,
        "kind": kind,
        "summary": _summary(picks),
        # comparação dos critérios, sempre com todas as recomendações do período
        "by_criteria": grouped(_criteria, everything),
        "by_market": grouped(lambda p: p.stat_label),
        "by_side": grouped(lambda p: p.side),
        "by_hit_rate": grouped(bucket),
        "pending": db.query(PropPick).filter(PropPick.result.is_(None)).count(),
        "recent": [
            {
                "player_name": p.player_name, "team_name": p.team_name, "opponent": p.opponent,
                "stat_label": p.stat_label, "line": p.line, "side": p.side, "hit_rate": p.hit_rate,
                "odds": p.odds, "book": p.book, "result": p.result, "actual": p.actual,
                "projection": p.projection, "ev": p.ev, "hit_pick": p.hit_pick,
                "game_time": _aware(p.game_time).isoformat() if p.game_time else None,
            }
            for p in picks[:50]
        ],
    }
