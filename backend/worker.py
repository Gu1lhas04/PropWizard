"""Worker: corre as tarefas agendadas fora da API.

É o único processo que vai buscar dados à NBA e aos sites de props de forma
periódica. A API só lê da BD e do Redis.

Uso: python worker.py
"""
import logging
import signal
import time
from datetime import datetime, timezone

from apscheduler.schedulers.blocking import BlockingScheduler

import config  # noqa: F401  (carrega o .env)
import jobs
from cache import release_lock, run_once_per, try_lock
from logging_setup import setup_logging

setup_logging()
logger = logging.getLogger("worker")


# --- tarefas -----------------------------------------------------------------

def refresh_live_games() -> None:
    """Mantém quentes no Redis o placar e os jogos a decorrer."""
    from clients import nba_live

    board = nba_live.refresh_scoreboard()
    for game in board.get("scoreboard", {}).get("games", []):
        game_id = game.get("gameId")
        status = game.get("gameStatus")
        # jogos a decorrer: sempre; terminados: uma última vez (ficam em cache 6h)
        if status == 2 or (status == 3 and run_once_per(f"final_warm:{game_id}", 6 * 3600)):
            try:
                nba_live.refresh_game(game_id)
            except Exception:
                logger.warning("Falha a atualizar o jogo %s", game_id, exc_info=True)


def grade_bets() -> None:
    from services.bet_grading import run_grading_job
    run_grading_job()


def refresh_gamelogs() -> None:
    from services.nba_stats import run_gamelog_refresh_job
    run_gamelog_refresh_job()


def update_scores() -> None:
    from services.nba_schedule import run_scores_update_job
    run_scores_update_job()


def update_schedule() -> None:
    from services.nba_schedule import run_schedule_update_job
    run_schedule_update_job()


def refresh_props() -> None:
    from scripts.fetch_props import run_props_scrape_job
    run_props_scrape_job()


# id -> (função, intervalo em segundos, correr logo ao arrancar, lock em segundos)
JOBS = {
    "refresh_live":     (refresh_live_games, 10,        True,  60),
    "grade_bets":       (grade_bets,         5 * 60,    False, 15 * 60),
    "refresh_gamelogs": (refresh_gamelogs,   60 * 60,   True,  50 * 60),
    "update_scores":    (update_scores,      60 * 60,   True,  50 * 60),
    "update_schedule":  (update_schedule,    6 * 3600,  True,  60 * 60),
    "refresh_props":    (refresh_props,      30 * 60,   False, 25 * 60),
}
assert set(JOBS) == set(jobs.JOB_IDS)


def run_job(job_id: str) -> None:
    """Corre uma tarefa com lock no Redis (nunca duas cópias ao mesmo tempo,
    mesmo com vários workers) e regista o resultado para o /admin/jobs."""
    fn, _, _, lock_ttl = JOBS[job_id]
    if not try_lock(f"job:{job_id}", lock_ttl):
        logger.info("%s já está a correr noutro processo — a saltar", job_id)
        return
    start = time.monotonic()
    try:
        fn()
        jobs.record_run(job_id, "ok", time.monotonic() - start)
    except Exception as e:
        logger.exception("Tarefa %s falhou", job_id)
        jobs.record_run(job_id, "error", time.monotonic() - start, error=str(e)[:500])
    finally:
        release_lock(f"job:{job_id}")


def build_scheduler() -> BlockingScheduler:
    scheduler = BlockingScheduler(timezone=timezone.utc)
    now = datetime.now(timezone.utc)
    for job_id, (_, seconds, run_now, _) in JOBS.items():
        # atenção: next_run_time=None deixaria a tarefa em pausa — só passar se for para correr já
        extra = {"next_run_time": now} if run_now else {}
        scheduler.add_job(
            run_job, "interval", seconds=seconds, args=[job_id], id=job_id,
            max_instances=1, coalesce=True, misfire_grace_time=seconds, **extra,
        )

    def housekeeping() -> None:
        # pedidos da API (/admin/...) para correr uma tarefa já
        for job_id in JOBS:
            if jobs.pop_trigger(job_id):
                logger.info("Pedido para correr %s agora", job_id)
                scheduler.modify_job(job_id, next_run_time=datetime.now(timezone.utc))
        next_runs = {
            j.id: j.next_run_time.isoformat() if j.next_run_time else None
            for j in scheduler.get_jobs() if j.id in JOBS
        }
        jobs.record_heartbeat(next_runs)

    scheduler.add_job(housekeeping, "interval", seconds=5, id="housekeeping",
                      next_run_time=now, max_instances=1, coalesce=True)
    return scheduler


def main() -> None:
    scheduler = build_scheduler()

    def _stop(signum, frame):
        logger.info("A parar o worker (sinal %s)", signum)
        scheduler.shutdown(wait=False)

    signal.signal(signal.SIGTERM, _stop)
    signal.signal(signal.SIGINT, _stop)
    logger.info("Worker a arrancar com %d tarefas: %s", len(JOBS), ", ".join(JOBS))
    scheduler.start()


if __name__ == "__main__":
    main()
