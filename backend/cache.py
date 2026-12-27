import contextlib
import json
import logging
import os
import time
from collections.abc import Callable
from typing import Any

import redis

_client: redis.Redis | None = None


def get_redis() -> redis.Redis:
    global _client
    if _client is None:
        _client = redis.from_url(os.getenv("REDIS_URL", "redis://redis:6379"), decode_responses=True)
    return _client


def cache_get(key: str):
    """Retorna o valor desserializado ou None se não existir / expirado."""
    try:
        raw = get_redis().get(key)
        if raw is None:
            return None
        return json.loads(raw)
    except Exception:
        return None


def cache_set(key: str, value, ttl_seconds: int):
    """Guarda o valor serializado com TTL em segundos."""
    with contextlib.suppress(Exception):
        get_redis().setex(key, ttl_seconds, json.dumps(value, default=str))


def cache_delete(key: str):
    with contextlib.suppress(Exception):
        get_redis().delete(key)


def cache_delete_pattern(pattern: str):
    """Remove todas as chaves que correspondem ao padrão (ex: 'analysis:*')."""
    try:
        keys = get_redis().keys(pattern)
        if keys:
            get_redis().delete(*keys)
    except Exception:
        pass


def cache_exists(key: str) -> bool:
    try:
        return bool(get_redis().exists(key))
    except Exception:
        return False


# ---------------------------------------------------------------------------
# Cache com lock (evita que N pedidos vão à NBA ao mesmo tempo)
# ---------------------------------------------------------------------------
_log = logging.getLogger(__name__)

STALE_PREFIX = "stale:"
LOCK_PREFIX = "lock:"


class CacheTimeout(Exception):
    """Outro processo está a buscar os dados e não há cópia antiga para devolver."""


def try_lock(key: str, ttl_seconds: int) -> bool:
    """SET NX: True se este processo ficou com o lock (ou se o Redis estiver em baixo)."""
    try:
        return bool(get_redis().set(LOCK_PREFIX + key, "1", nx=True, ex=ttl_seconds))
    except Exception:
        return True


def release_lock(key: str) -> None:
    cache_delete(LOCK_PREFIX + key)


def run_once_per(key: str, seconds: int) -> bool:
    """True no máximo uma vez a cada `seconds` (entre todos os processos)."""
    try:
        return bool(get_redis().set("once:" + key, "1", nx=True, ex=seconds))
    except Exception:
        return True


def _store(key: str, value: Any, ttl: int | Callable[[Any], int], stale_ttl: int) -> None:
    ttl_seconds = ttl(value) if callable(ttl) else ttl
    cache_set(key, value, ttl_seconds)
    cache_set(STALE_PREFIX + key, value, max(stale_ttl, ttl_seconds))


def get_or_fetch(
    key: str,
    fetch: Callable[[], Any],
    ttl: int | Callable[[Any], int],
    *,
    stale_ttl: int = 3600,
    lock_ttl: int = 20,
    wait_seconds: float = 5.0,
) -> Any:
    """Devolve o valor em cache ou vai buscá-lo com `fetch()`.

    - Só um processo de cada vez chama `fetch()` para a mesma chave; os outros
      esperam pelo resultado (até `wait_seconds`).
    - Se `fetch()` falhar, devolve a última cópia boa (`stale:`) se existir.
    - `ttl` pode ser uma função do valor (ex: jogos acabados ficam mais tempo).
    - `fetch()` não deve devolver None.
    """
    value = cache_get(key)
    if value is not None:
        return value

    if try_lock(key, lock_ttl):
        try:
            value = fetch()
        except Exception:
            stale = cache_get(STALE_PREFIX + key)
            if stale is not None:
                _log.warning("Falha a atualizar %s — a usar cópia antiga", key)
                return stale
            raise
        finally:
            release_lock(key)
        _store(key, value, ttl, stale_ttl)
        return value

    # Outro processo está a ir buscar — esperar pelo resultado dele
    deadline = time.monotonic() + wait_seconds
    while time.monotonic() < deadline:
        time.sleep(0.1)
        value = cache_get(key)
        if value is not None:
            return value
    stale = cache_get(STALE_PREFIX + key)
    if stale is not None:
        return stale
    raise CacheTimeout(key)


def refresh(
    key: str,
    fetch: Callable[[], Any],
    ttl: int | Callable[[Any], int],
    *,
    stale_ttl: int = 3600,
) -> Any:
    """Força a atualização (usado pelo worker para manter a cache quente)."""
    value = fetch()
    _store(key, value, ttl, stale_ttl)
    return value
