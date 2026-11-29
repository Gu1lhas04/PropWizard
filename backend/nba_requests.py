"""Fila de pedidos à NBA (stats.nba.com), da API para o worker.

A API nunca chama o stats.nba.com (bloqueia servidores na cloud). Quando
precisa de dados que ainda não tem, pede-os aqui; o worker processa a fila
a cada poucos segundos e guarda o resultado na BD / Redis.
"""
import json
import logging

from cache import get_redis, run_once_per

logger = logging.getLogger(__name__)

QUEUE_KEY = "nba:requests"
DEFAULT_DEDUPE_SECONDS = 120


def request(kind: str, dedupe_seconds: int = DEFAULT_DEDUPE_SECONDS, **params) -> bool:
    """Põe um pedido na fila. Pedidos iguais dentro de `dedupe_seconds` são ignorados.

    Devolve True se ficou na fila.
    """
    key = kind + ":" + ",".join(f"{k}={v}" for k, v in sorted(params.items()))
    if not run_once_per(f"nba_req:{key}", dedupe_seconds):
        return False
    try:
        get_redis().rpush(QUEUE_KEY, json.dumps({"kind": kind, "params": params}))
        return True
    except Exception:
        logger.warning("Não foi possível pôr o pedido %s na fila", key)
        return False


def pop(max_items: int = 20) -> list[dict]:
    """Tira até `max_items` pedidos da fila (usado pelo worker)."""
    items = []
    try:
        r = get_redis()
        for _ in range(max_items):
            raw = r.lpop(QUEUE_KEY)
            if raw is None:
                break
            items.append(json.loads(raw))
    except Exception:
        logger.warning("Não foi possível ler a fila de pedidos à NBA", exc_info=True)
    return items


def pending() -> int:
    try:
        return int(get_redis().llen(QUEUE_KEY))
    except Exception:
        return 0
