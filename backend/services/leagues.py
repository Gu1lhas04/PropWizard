"""Classificação das apostas simuladas e ligas privadas entre amigos.

Todos começam com os mesmos €1000 virtuais, por isso a comparação é justa.
Conta só o que já está decidido (apostas ganhas e perdidas; anuladas e
pendentes não contam). Ordena pelo lucro; em empate, pela rentabilidade (ROI).
"""
import re
import secrets
import string
from datetime import datetime, timedelta, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session, selectinload

from models import Bet, League, LeagueMember, User
from services.errors import NotFoundError, ServiceError

PERIODS = {"7d": 7, "30d": 30, "all": None}
USERNAME_RE = re.compile(r"^[A-Za-z0-9_.]{3,20}$")
LEADERBOARD_SIZE = 50
MAX_LEAGUES_PER_USER = 10
CODE_ALPHABET = string.ascii_uppercase + string.digits


# --- nome público ------------------------------------------------------------

def set_username(db: Session, user: User, username: str) -> User:
    username = username.strip()
    if not USERNAME_RE.match(username):
        raise ServiceError("O nome tem de ter 3 a 20 letras, números, _ ou .", 400)
    taken = (
        db.query(User.id)
        .filter(func.lower(User.username) == username.lower(), User.id != user.id)
        .first()
    )
    if taken:
        raise ServiceError("Esse nome já está a ser usado", 409)
    user.username = username
    db.commit()
    return user


def _require_username(user: User) -> None:
    if not user.username:
        raise ServiceError("Escolhe primeiro um nome público", 400)


# --- classificação -----------------------------------------------------------

def _since(period: str) -> datetime | None:
    if period not in PERIODS:
        raise ServiceError("Período inválido (7d, 30d ou all)", 400)
    days = PERIODS[period]
    return datetime.now(timezone.utc) - timedelta(days=days) if days else None


def _profit(bet: Bet) -> float:
    if bet.status == "LOST":
        return -bet.wager_amount
    odds = 1.0
    for item in bet.items:
        if item.result != "VOID":          # seleções anuladas saem da múltipla
            odds *= item.odds
    return bet.wager_amount * odds - bet.wager_amount


def _stats(db: Session, user_ids: set[int] | None, period: str) -> dict[int, dict]:
    since = _since(period)
    q = db.query(Bet).options(selectinload(Bet.items)).filter(Bet.status.in_(("WON", "LOST")))
    if user_ids is not None:
        q = q.filter(Bet.user_id.in_(user_ids))
    if since is not None:
        q = q.filter(Bet.created_at >= since)
    stats: dict[int, dict] = {}
    for bet in q.all():
        s = stats.setdefault(bet.user_id, {"bets": 0, "won": 0, "staked": 0.0, "profit": 0.0})
        s["bets"] += 1
        s["won"] += bet.status == "WON"
        s["staked"] += bet.wager_amount
        s["profit"] += _profit(bet)
    return stats


def _rank(users: list[User], stats: dict[int, dict], me: User) -> list[dict]:
    rows = []
    for u in users:
        s = stats.get(u.id, {"bets": 0, "won": 0, "staked": 0.0, "profit": 0.0})
        rows.append({
            "user_id": u.id,
            "username": u.username or f"Jogador {u.id}",
            "bets": s["bets"],
            "won": s["won"],
            "profit": round(s["profit"], 2),
            "roi": round(s["profit"] / s["staked"] * 100, 1) if s["staked"] else 0.0,
            "is_me": u.id == me.id,
        })
    rows.sort(key=lambda r: (-r["profit"], -r["roi"], -r["bets"], r["username"].lower()))
    for i, r in enumerate(rows, start=1):
        r["rank"] = i
    return rows


def leaderboard(db: Session, me: User, period: str) -> dict:
    """Top geral: utilizadores com nome público e pelo menos uma aposta decidida no período."""
    stats = _stats(db, None, period)
    users = db.query(User).filter(User.id.in_(stats), User.username.isnot(None)).all() if stats else []
    rows = _rank(users, stats, me)
    mine = next((r for r in rows if r["is_me"]), None)
    return {"period": period, "rows": rows[:LEADERBOARD_SIZE], "me": mine, "total": len(rows)}


# --- ligas -------------------------------------------------------------------

def _new_code(db: Session) -> str:
    while True:
        code = "".join(secrets.choice(CODE_ALPHABET) for _ in range(8))
        if not db.query(League.id).filter(League.code == code).first():
            return code


def _summary(db: Session, league: League, me: User) -> dict:
    members = db.query(func.count(LeagueMember.user_id)).filter(LeagueMember.league_id == league.id).scalar()
    return {"id": league.id, "name": league.name, "code": league.code,
            "members": members, "is_owner": league.owner_id == me.id}


def my_leagues(db: Session, me: User) -> list[dict]:
    leagues = (
        db.query(League).join(LeagueMember, LeagueMember.league_id == League.id)
        .filter(LeagueMember.user_id == me.id).order_by(League.created_at).all()
    )
    return [_summary(db, lg, me) for lg in leagues]


def create_league(db: Session, me: User, name: str) -> dict:
    _require_username(me)
    name = name.strip()
    if not 3 <= len(name) <= 40:
        raise ServiceError("O nome da liga tem de ter 3 a 40 caracteres", 400)
    count = db.query(func.count(LeagueMember.league_id)).filter(LeagueMember.user_id == me.id).scalar()
    if count >= MAX_LEAGUES_PER_USER:
        raise ServiceError(f"Só podes estar em {MAX_LEAGUES_PER_USER} ligas", 400)
    league = League(name=name, code=_new_code(db), owner_id=me.id)
    db.add(league)
    db.flush()
    db.add(LeagueMember(league_id=league.id, user_id=me.id))
    db.commit()
    return _summary(db, league, me)


def join_league(db: Session, me: User, code: str) -> dict:
    _require_username(me)
    league = db.query(League).filter(League.code == code.strip().upper()).first()
    if league is None:
        raise NotFoundError("Não há nenhuma liga com esse código")
    exists = db.query(LeagueMember).filter_by(league_id=league.id, user_id=me.id).first()
    if not exists:
        count = db.query(func.count(LeagueMember.league_id)).filter(LeagueMember.user_id == me.id).scalar()
        if count >= MAX_LEAGUES_PER_USER:
            raise ServiceError(f"Só podes estar em {MAX_LEAGUES_PER_USER} ligas", 400)
        db.add(LeagueMember(league_id=league.id, user_id=me.id))
        db.commit()
    return _summary(db, league, me)


def _membership(db: Session, me: User, league_id: int) -> League:
    league = db.get(League, league_id)
    member = league and db.query(LeagueMember).filter_by(league_id=league_id, user_id=me.id).first()
    if not member:
        raise NotFoundError("Liga não encontrada")
    return league


def league_table(db: Session, me: User, league_id: int, period: str) -> dict:
    """Classificação da liga: todos os membros, mesmo os que ainda não apostaram."""
    league = _membership(db, me, league_id)
    member_ids = {uid for (uid,) in db.query(LeagueMember.user_id).filter(LeagueMember.league_id == league_id)}
    users = db.query(User).filter(User.id.in_(member_ids)).all()
    rows = _rank(users, _stats(db, member_ids, period), me)
    return {**_summary(db, league, me), "period": period, "rows": rows}


def leave_league(db: Session, me: User, league_id: int) -> None:
    """Sair; se era o dono, a liga passa para o membro mais antigo (ou é apagada se ficar vazia)."""
    league = _membership(db, me, league_id)
    db.query(LeagueMember).filter_by(league_id=league_id, user_id=me.id).delete()
    if league.owner_id == me.id:
        heir = (
            db.query(LeagueMember).filter(LeagueMember.league_id == league_id)
            .order_by(LeagueMember.joined_at).first()
        )
        if heir:
            league.owner_id = heir.user_id
        else:
            db.delete(league)
    db.commit()
