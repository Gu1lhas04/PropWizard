"""Cookie de sessão: criar, apagar e renovar automaticamente.

O token dura JWT_EXPIRE_MINUTES (30 dias por defeito). Enquanto o utilizador
usa o site, o middleware em main.py emite um token novo no máximo uma vez a
cada SESSION_REFRESH_AFTER — quem usa o site regularmente nunca é posto fora.
"""
from datetime import datetime, timedelta, timezone

import config
from utils.jwt_utils import JWT_EXPIRE_MINUTES, create_access_token, verify_access_token

SESSION_COOKIE = "token"
SESSION_REFRESH_AFTER = timedelta(days=1)


def set_session_cookie(response, user_id: int) -> None:
    response.set_cookie(
        key=SESSION_COOKIE,
        value=create_access_token({"sub": str(user_id)}),
        max_age=JWT_EXPIRE_MINUTES * 60,   # sobrevive a fechar o browser
        path="/",
        httponly=True,
        secure=config.COOKIE_SECURE,
        samesite=config.COOKIE_SAMESITE,
    )


def clear_session_cookie(response) -> None:
    response.delete_cookie(
        key=SESSION_COOKIE, path="/", httponly=True,
        secure=config.COOKIE_SECURE, samesite=config.COOKIE_SAMESITE,
    )


def user_id_needing_refresh(token: str | None) -> int | None:
    """Devolve o user id se o token é válido mas foi emitido há mais de um dia."""
    if not token:
        return None
    payload = verify_access_token(token)
    if not payload or not payload.get("sub"):
        return None
    issued = payload.get("iat")
    if issued is not None:
        issued_at = datetime.fromtimestamp(issued, tz=timezone.utc)
        if datetime.now(timezone.utc) - issued_at < SESSION_REFRESH_AFTER:
            return None
    try:
        return int(payload["sub"])
    except (TypeError, ValueError):
        return None
