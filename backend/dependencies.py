import secrets
from datetime import datetime, timedelta, timezone

from fastapi import Depends, Header, HTTPException, Request
from sqlalchemy.orm import Session

import config
from database import get_db
from models import User
from utils.jwt_utils import verify_access_token


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    """Extrai o utilizador autenticado a partir do cookie JWT."""
    token = request.cookies.get("token")
    if not token:
        raise HTTPException(status_code=401, detail="Não autenticado")

    payload = verify_access_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Token inválido ou expirado")

    user_id = payload.get("sub")
    try:
        user_id = int(user_id)
    except (TypeError, ValueError):
        raise HTTPException(status_code=401, detail="Token inválido")

    user = db.query(User).filter(User.id == user_id).first()
    if not user or user.is_active is False:
        raise HTTPException(status_code=401, detail="Utilizador não encontrado")

    return user


def is_premium(user: User) -> bool:
    """Premium só conta se o tier for premium E a subscrição ainda não tiver expirado.

    Sem data de expiração (ex: premium atribuído manualmente) considera-se ativo.
    """
    if user.subscription_tier != "premium":
        return False
    expires_at = user.subscription_expires_at
    if expires_at is None:
        return True
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    grace = timedelta(hours=config.PREMIUM_GRACE_HOURS)
    return datetime.now(timezone.utc) < expires_at + grace


def effective_tier(user: User) -> str:
    return "premium" if is_premium(user) else "free"


def require_premium(user: User = Depends(get_current_user)) -> User:
    if not is_premium(user):
        raise HTTPException(status_code=403, detail="Esta funcionalidade requer plano Premium")
    return user


def require_admin(x_admin_key: str | None = Header(default=None)) -> None:
    """Protege os endpoints /admin/* com uma chave enviada no header X-Admin-Key."""
    if not config.ADMIN_API_KEY:
        raise HTTPException(status_code=403, detail="Endpoints de admin desativados (ADMIN_API_KEY não definido)")
    if not x_admin_key or not secrets.compare_digest(x_admin_key, config.ADMIN_API_KEY):
        raise HTTPException(status_code=403, detail="Acesso negado")
