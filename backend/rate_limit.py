"""Limite de tentativas (janela fixa no Redis).

Se o Redis estiver em baixo não bloqueia ninguém (fail-open): mais vale o
login funcionar do que ficar toda a gente de fora.
"""
import contextlib
import logging

from fastapi import HTTPException

from cache import get_redis

logger = logging.getLogger(__name__)


def check(key: str, limit: int, window_seconds: int) -> None:
    """Conta uma tentativa; levanta 429 se passar de `limit` na janela."""
    try:
        r = get_redis()
        redis_key = f"ratelimit:{key}"
        count = r.incr(redis_key)
        if count == 1:
            r.expire(redis_key, window_seconds)
        if count > limit:
            retry_after = max(int(r.ttl(redis_key) or window_seconds), 1)
            minutes = max(retry_after // 60, 1)
            raise HTTPException(
                status_code=429,
                detail=f"Demasiadas tentativas. Tenta de novo daqui a {minutes} min.",
                headers={"Retry-After": str(retry_after)},
            )
    except HTTPException:
        raise
    except Exception:
        logger.warning("Rate limit indisponível (Redis?) — a deixar passar", exc_info=True)


def reset(key: str) -> None:
    with contextlib.suppress(Exception):
        get_redis().delete(f"ratelimit:{key}")
