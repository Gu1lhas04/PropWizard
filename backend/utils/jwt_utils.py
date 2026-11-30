from datetime import datetime, timedelta, timezone
import logging
import os

import jwt

import config  # noqa: F401  (garante que o .env está carregado)

logger = logging.getLogger(__name__)

JWT_SECRET = os.environ.get("JWT_SECRET", "").strip()
JWT_ALGORITHM = "HS256"
# Sessão de 30 dias, renovada automaticamente (ver utils/session.py)
JWT_EXPIRE_MINUTES = int(os.environ.get("JWT_EXPIRE_MINUTES", str(30 * 24 * 60)))

if not JWT_SECRET:
    raise RuntimeError(
        "JWT_SECRET não está definido. Gera um com: "
        "python -c \"import secrets; print(secrets.token_urlsafe(48))\""
    )
if len(JWT_SECRET) < 32:
    logger.warning("JWT_SECRET tem menos de 32 caracteres — usa um segredo mais longo.")


def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    now = datetime.now(timezone.utc)
    to_encode.update({"iat": now, "exp": now + timedelta(minutes=JWT_EXPIRE_MINUTES)})
    return jwt.encode(to_encode, JWT_SECRET, algorithm=JWT_ALGORITHM)


def verify_access_token(token: str):
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except jwt.PyJWTError:
        return None
