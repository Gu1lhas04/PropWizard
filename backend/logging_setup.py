"""Configuração central de logging (API e worker)."""
import logging
import os


def setup_logging() -> None:
    level = os.getenv("LOG_LEVEL", "INFO").upper()
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)-7s %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    # Bibliotecas muito faladoras
    for noisy in ("urllib3", "apscheduler.executors.default", "httpx"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
    # "skipped: maximum number of running instances reached" é esperado na fila de
    # pedidos à NBA (job de 3s) quando um pedido demora; as falhas reais são
    # registadas pelo próprio worker
    logging.getLogger("apscheduler.scheduler").setLevel(logging.ERROR)
