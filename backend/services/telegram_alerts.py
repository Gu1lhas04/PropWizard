"""Alertas no Telegram.

Ligar a conta: a app pede um código (POST /telegram/link) e abre
t.me/<bot>?start=<código>; quando o utilizador carrega em "Começar", o bot
recebe "/start <código>" e o worker (job telegram_updates) liga a conversa à
conta. "/parar" desliga.

Alertas (cada um pode ser desligado na app):
- bets:          uma aposta foi corrigida (ganha / perdida / anulada);
- my_injuries:   um jogador de uma aposta pendente passou a OUT ou duvidoso;
- prop_injuries: (Premium) um jogador com props hoje passou a OUT — as linhas
                 dos colegas podem ainda não ter mexido.
"""
import html
import logging
import secrets
from collections import defaultdict

from sqlalchemy.orm import Session

import config
from cache import cache_delete, cache_get, cache_set
from clients import telegram
from models import Bet, BetItem, PlayerProp, PlayerStatusHistory, User

logger = logging.getLogger(__name__)

LINK_TTL_SECONDS = 10 * 60
LINK_PREFIX = "telegram:link:"
OFFSET_KEY = "telegram:offset"
ALERT_STATUSES = {"out": "OUT", "doubtful": "duvidoso"}
DEFAULT_PREFS = {"bets": True, "my_injuries": True, "prop_injuries": True}
PREMIUM_ONLY = {"prop_injuries"}


def prefs_of(user: User) -> dict:
    return {**DEFAULT_PREFS, **(user.telegram_alerts or {})}


def wants(user: User, alert: str) -> bool:
    from dependencies import is_premium
    if user.telegram_chat_id is None or not prefs_of(user).get(alert):
        return False
    return alert not in PREMIUM_ONLY or is_premium(user)


# --- ligar a conta -----------------------------------------------------------

def create_link(user: User) -> str:
    """URL do bot com um código de uso único (válido 10 minutos)."""
    code = secrets.token_urlsafe(12)
    cache_set(LINK_PREFIX + code, user.id, LINK_TTL_SECONDS)
    return f"https://t.me/{config.TELEGRAM_BOT_USERNAME}?start={code}"


def unlink(db: Session, user: User) -> None:
    user.telegram_chat_id = None
    db.commit()


def _send(db: Session, user: User, text: str) -> bool:
    """Envia; se o utilizador bloqueou o bot, desliga a conta (não insistir)."""
    try:
        telegram.send_message(user.telegram_chat_id, text)
        return True
    except telegram.TelegramBlocked:
        logger.info("Telegram: o utilizador %s bloqueou o bot; a desligar", user.id)
        unlink(db, user)
    except Exception:
        logger.warning("Telegram: falhou o envio ao utilizador %s", user.id, exc_info=True)
    return False


def send_test(db: Session, user: User) -> bool:
    return _send(db, user, "✅ <b>PropWizard</b>: os alertas estão a funcionar.")


def _reply(chat_id: int, text: str) -> None:
    try:
        telegram.send_message(chat_id, text)
    except Exception:
        logger.warning("Telegram: falhou a resposta para %s", chat_id, exc_info=True)


def _handle_message(db: Session, chat_id: int, text: str) -> None:
    command, _, arg = text.strip().partition(" ")
    command = command.split("@")[0].lower()
    if command == "/start" and arg:
        user_id = cache_get(LINK_PREFIX + arg.strip())
        user = db.get(User, user_id) if user_id else None
        if user is None:
            _reply(chat_id, "Este link já expirou. Volta à app e carrega outra vez em <b>Ligar ao Telegram</b>.")
            return
        cache_delete(LINK_PREFIX + arg.strip())
        # a mesma conversa só pode estar ligada a uma conta
        for other in db.query(User).filter(User.telegram_chat_id == chat_id, User.id != user.id).all():
            other.telegram_chat_id = None
        user.telegram_chat_id = chat_id
        if user.telegram_alerts is None:
            user.telegram_alerts = dict(DEFAULT_PREFS)
        db.commit()
        _reply(chat_id, "🔔 Conta ligada! Vais receber aqui os alertas do <b>PropWizard</b>.\n"
                        "Escolhe quais na app (Alertas). Para desligar, escreve /parar.")
    elif command in ("/parar", "/stop"):
        for user in db.query(User).filter(User.telegram_chat_id == chat_id).all():
            user.telegram_chat_id = None
        db.commit()
        _reply(chat_id, "Alertas desligados. Para voltar a ligar, usa o botão na app.")
    else:
        _reply(chat_id, "Olá! Para receberes alertas, liga a conta na app do PropWizard (Alertas → Ligar ao Telegram).")


def process_updates(db: Session) -> int:
    """Lê as mensagens novas enviadas ao bot. Devolve quantas tratou."""
    if not telegram.configured():
        return 0
    offset = cache_get(OFFSET_KEY)
    updates = telegram.get_updates(offset)
    for update in updates:
        message = update.get("message") or {}
        chat_id = (message.get("chat") or {}).get("id")
        text = message.get("text")
        if chat_id and text:
            _handle_message(db, chat_id, text)
        cache_set(OFFSET_KEY, update["update_id"] + 1, 30 * 24 * 3600)
    return len(updates)


# --- alertas -----------------------------------------------------------------

def _pick(item: BetItem) -> str:
    return f"{html.escape(item.player_name)} {item.selection.title()} {item.line} {html.escape(item.stat_label or '')}"


def notify_graded_bets(db: Session, bet_ids: list[int]) -> int:
    """Avisa os donos das apostas que acabaram de ser corrigidas."""
    if not telegram.configured() or not bet_ids:
        return 0
    sent = 0
    bets = db.query(Bet).filter(Bet.id.in_(bet_ids), Bet.status != "PENDING").all()
    for bet in bets:
        user = db.get(User, bet.user_id)
        if user is None or not wants(user, "bets"):
            continue
        title = {"WON": "✅ Aposta ganha", "LOST": "❌ Aposta perdida", "CANCELLED": "↩️ Aposta anulada"}.get(bet.status)
        if not title:
            continue
        lines = [f"<b>{title}</b> · odd {bet.total_odds:.2f}"]
        for item in bet.items:
            mark = {"WON": "✅", "LOST": "❌", "VOID": "↩️"}.get(item.result or "", "•")
            lines.append(f"{mark} {_pick(item)}")
        sent += _send(db, user, "\n".join(lines))
    return sent


def notify_status_changes(db: Session, after_id: int) -> int:
    """Avisa sobre jogadores que passaram a OUT/duvidoso (registos com id > after_id)."""
    if not telegram.configured():
        return 0
    changes = (
        db.query(PlayerStatusHistory)
        .filter(PlayerStatusHistory.id > after_id, PlayerStatusHistory.status.in_(ALERT_STATUSES))
        .order_by(PlayerStatusHistory.id)
        .all()
    )
    if not changes:
        return 0

    def label(h: PlayerStatusHistory) -> str:
        team = f" ({html.escape(h.team)})" if h.team else ""
        return f"<b>{html.escape(h.player_name)}</b>{team} → {ALERT_STATUSES[h.status]}"

    messages: dict[int, list[str]] = defaultdict(list)   # user_id -> linhas
    users: dict[int, User] = {}

    # 1) jogadores das apostas pendentes de cada utilizador
    ids = {h.player_id for h in changes if h.player_id}
    names = {h.player_name for h in changes}
    pending = (
        db.query(BetItem, Bet)
        .join(Bet, Bet.id == BetItem.bet_id)
        .filter(Bet.status == "PENDING", BetItem.result.is_(None))
        .filter((BetItem.player_id.in_(ids)) | (BetItem.player_name.in_(names)))
        .all()
    )
    for h in changes:
        for item, bet in pending:
            if item.player_id == h.player_id or item.player_name == h.player_name:
                user = users.setdefault(bet.user_id, db.get(User, bet.user_id))
                if user and wants(user, "my_injuries"):
                    line = f"⚠️ {label(h)} — tens uma aposta: {_pick(item)}"
                    if line not in messages[user.id]:
                        messages[user.id].append(line)

    # 2) Premium: jogadores com props hoje que passaram a OUT
    prop_players = {p.player_id for p in db.query(PlayerProp.player_id).filter(PlayerProp.player_id.isnot(None))}
    prop_names = {n for (n,) in db.query(PlayerProp.player_name).all()}
    outs = [h for h in changes if h.status == "out" and (h.player_id in prop_players or h.player_name in prop_names)]
    if outs:
        for user in db.query(User).filter(User.telegram_chat_id.isnot(None)).all():
            if not wants(user, "prop_injuries"):
                continue
            users[user.id] = user
            for h in outs:
                line = f"🚨 {label(h)} — as props dos colegas podem ainda não ter mexido"
                if not any(h.player_name in m for m in messages[user.id]):
                    messages[user.id].append(line)

    sent = 0
    for user_id, lines in messages.items():
        if lines:
            sent += _send(db, users[user_id], "<b>Lesões / ausências</b>\n" + "\n".join(lines))
    return sent
