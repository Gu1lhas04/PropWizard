from datetime import datetime, timedelta, timezone
import logging
import os

import jwt

import config  # noqa: F401  (garante que o .env está carregado)

logger = logging.getLogger(__name__)

JWT_SECRET = os.environ.get("JWT_SECRET", "").strip()
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_MINUTES = int(os.environ.get("JWT_EXPIRE_MINUTES", "60"))

if not JWT_SECRET:
    raise RuntimeError(
        "JWT_SECRET não está definido. Gera um com: "
        "python -c \"import secrets; print(secrets.token_urlsafe(48))\""
    )
if len(JWT_SECRET) < 32:
    logger.warning("JWT_SECRET tem menos de 32 caracteres — usa um segredo mais longo.")


def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=JWT_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, JWT_SECRET, algorithm=JWT_ALGORITHM)


def verify_access_token(token: str):
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except jwt.PyJWTError:
        return None
