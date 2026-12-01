"""Alertas no Telegram.

Ligar a conta: a app pede um código (POST /telegram/link) e abre
t.me/<bot>?start=<código>; quando o utilizador carrega em "Começar", o bot
recebe "/start <código>" e o worker (job telegram_updates) liga a conversa à
conta. "/parar" desliga.

Alertas (cada um pode ser desligado na app):
- bets:          uma aposta foi corrigida (ganha / perdida / anulada);
- lineups:       a Rotowire confirmou o cinco inicial de uma equipa (desligado
                 por defeito: são duas mensagens por jogo);
- prop_injuries: (Premium) um jogador com props hoje passou a OUT — as linhas
                 dos colegas podem ainda não ter mexido.
"""
import html
import logging
import secrets

from sqlalchemy.orm import Session

import config
from cache import cache_delete, cache_exists, cache_get, cache_set
from clients import telegram
from models import Bet, BetItem, PlayerProp, PlayerStatusHistory, User

logger = logging.getLogger(__name__)

LINK_TTL_SECONDS = 10 * 60
LINK_PREFIX = "telegram:link:"
OFFSET_KEY = "telegram:offset"
DEFAULT_PREFS = {"bets": True, "lineups": False, "prop_injuries": True}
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
    """Premium: jogadores com props que passaram a OUT (registos com id > after_id)."""
    if not telegram.configured():
        return 0
    outs = (
        db.query(PlayerStatusHistory)
        .filter(PlayerStatusHistory.id > after_id, PlayerStatusHistory.status == "out")
        .order_by(PlayerStatusHistory.id)
        .all()
    )
    prop_players = {pid for (pid,) in db.query(PlayerProp.player_id).filter(PlayerProp.player_id.isnot(None))}
    prop_names = {n for (n,) in db.query(PlayerProp.player_name).all()}
    outs = [h for h in outs if h.player_id in prop_players or h.player_name in prop_names]
    if not outs:
        return 0

    lines, seen = [], set()
    for h in outs:
        if h.player_name in seen:
            continue
        seen.add(h.player_name)
        team = f" ({html.escape(h.team)})" if h.team else ""
        lines.append(f"🚨 <b>{html.escape(h.player_name)}</b>{team} → OUT")
    text = ("<b>Ausências com props</b>\n" + "\n".join(lines)
            + "\n\nAs props dos colegas podem ainda não ter mexido.")

    sent = 0
    for user in db.query(User).filter(User.telegram_chat_id.isnot(None)).all():
        if wants(user, "prop_injuries"):
            sent += _send(db, user, text)
    return sent


LINEUP_SENT_PREFIX = "telegram:lineup:"


def notify_confirmed_lineups(db: Session, lineups: dict, game_date: str) -> int:
    """Avisa quando o cinco inicial de uma equipa passa a confirmado (uma vez por equipa e dia)."""
    if not telegram.configured():
        return 0
    blocks = []
    for game in (lineups or {}).get("games", []):
        for side, other in (("away", "home"), ("home", "away")):
            team = game.get(f"{side}_team")
            if not team or game.get(f"{side}_confirmed") is not True:
                continue
            key = f"{LINEUP_SENT_PREFIX}{game_date}:{team}"
            if cache_exists(key):
                continue
            cache_set(key, 1, 2 * 24 * 3600)
            starters = [p for p in game.get(f"{side}_players") or [] if p.get("is_starter") and p.get("name")][:5]
            vs = "@" if side == "away" else "vs"
            lines = [f"✅ <b>{html.escape(team)}</b> {vs} {html.escape(game.get(f'{other}_team') or '')}"]
            for p in starters:
                pos = f"{html.escape(p['position'])} " if p.get("position") else ""
                lines.append(f"   {pos}{html.escape(p['name'])}")
            blocks.append("\n".join(lines))
    if not blocks:
        return 0

    text = "<b>Cinco inicial confirmado</b>\n\n" + "\n\n".join(blocks)
    sent = 0
    for user in db.query(User).filter(User.telegram_chat_id.isnot(None)).all():
        if wants(user, "lineups"):
            sent += _send(db, user, text)
    return sent
