"""Alertas no Telegram: ligar a conta ao bot e escolher os alertas."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

import config
from clients import telegram as telegram_client
from database import get_db
from dependencies import get_current_user, is_premium
from models import User
from schemas import TelegramLinkResponse, TelegramPrefs, TelegramStatus
from services import telegram_alerts

router = APIRouter(prefix="/telegram", tags=["Telegram"])


def _status(user: User) -> TelegramStatus:
    return TelegramStatus(
        available=telegram_client.configured() and bool(config.TELEGRAM_BOT_USERNAME),
        linked=user.telegram_chat_id is not None,
        bot_username=config.TELEGRAM_BOT_USERNAME or None,
        premium=is_premium(user),
        prefs=TelegramPrefs(**telegram_alerts.prefs_of(user)),
    )


def _require_available() -> None:
    if not (telegram_client.configured() and config.TELEGRAM_BOT_USERNAME):
        raise HTTPException(status_code=503, detail="Os alertas no Telegram não estão configurados")


@router.get("", response_model=TelegramStatus)
def get_status(user: User = Depends(get_current_user)):
    return _status(user)


@router.post("/link", response_model=TelegramLinkResponse)
def create_link(user: User = Depends(get_current_user)):
    """Link para o bot com um código de uso único; o worker liga a conta quando o bot o recebe."""
    _require_available()
    return TelegramLinkResponse(url=telegram_alerts.create_link(user))


@router.delete("/link", response_model=TelegramStatus)
def unlink(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    telegram_alerts.unlink(db, user)
    return _status(user)


@router.put("/prefs", response_model=TelegramStatus)
def update_prefs(prefs: TelegramPrefs, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    user.telegram_alerts = prefs.model_dump()
    db.commit()
    return _status(user)


@router.post("/test", response_model=TelegramStatus)
def send_test(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _require_available()
    if user.telegram_chat_id is None:
        raise HTTPException(status_code=400, detail="A conta ainda não está ligada ao Telegram")
    if not telegram_alerts.send_test(db, user):
        raise HTTPException(status_code=502, detail="Não foi possível enviar a mensagem de teste")
    return _status(user)
