"""Cliente da Bot API do Telegram (https://core.telegram.org/bots/api).

Só o worker o usa: envia os alertas e lê as mensagens enviadas ao bot
(getUpdates, sem webhook — funciona também com o worker em casa).
"""
import logging

import requests

import config

logger = logging.getLogger(__name__)

API = "https://api.telegram.org/bot{token}/{method}"
TIMEOUT_SECONDS = 15


class TelegramBlocked(Exception):
    """O utilizador bloqueou o bot ou apagou a conversa: deixar de lhe enviar."""


def configured() -> bool:
    return bool(config.TELEGRAM_BOT_TOKEN)


def _call(method: str, **params) -> dict:
    response = requests.post(
        API.format(token=config.TELEGRAM_BOT_TOKEN, method=method), json=params, timeout=TIMEOUT_SECONDS
    )
    if response.status_code == 403:
        raise TelegramBlocked(response.text)
    response.raise_for_status()
    return response.json().get("result")


def send_message(chat_id: int, text: str) -> None:
    """Envia uma mensagem (HTML simples: <b>, <i>, <a>)."""
    _call("sendMessage", chat_id=chat_id, text=text, parse_mode="HTML", disable_web_page_preview=True)


def get_updates(offset: int | None) -> list[dict]:
    params = {"timeout": 0, "allowed_updates": ["message"]}
    if offset is not None:
        params["offset"] = offset
    return _call("getUpdates", **params) or []
