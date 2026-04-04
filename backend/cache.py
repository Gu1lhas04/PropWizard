import json
import os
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
    try:
        get_redis().setex(key, ttl_seconds, json.dumps(value, default=str))
    except Exception:
        pass


def cache_delete(key: str):
    try:
        get_redis().delete(key)
    except Exception:
        pass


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
