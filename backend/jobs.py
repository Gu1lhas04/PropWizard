"""Estado das tarefas agendadas, partilhado entre o worker e a API (via Redis)."""
import json
from datetime import datetime, timezone

from cache import cache_delete, cache_exists, cache_get, cache_set, get_redis

STATUS_PREFIX = "jobs:status:"
TRIGGER_PREFIX = "jobs:trigger:"
SCHEDULE_KEY = "jobs:schedule"
HEARTBEAT_KEY = "worker:heartbeat"
HEARTBEAT_TTL = 60

JOB_IDS = (
    "refresh_live",
    "grade_bets",
    "refresh_gamelogs",
    "update_scores",
    "update_schedule",
    "refresh_props",
    "nba_requests",
    "refresh_tracking",
    "track_injuries",
    "backfill_gamelogs",
    "telegram_updates",
    "snapshot_picks",
)


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


# --- worker ------------------------------------------------------------------

def record_run(job_id: str, status: str, duration_s: float, error: str | None = None) -> None:
    cache_set(STATUS_PREFIX + job_id, {
        "last_run": now_iso(),
        "last_status": status,
        "duration_s": round(duration_s, 2),
        "error": error,
    }, 7 * 24 * 3600)


def record_heartbeat(next_runs: dict[str, str | None]) -> None:
    cache_set(HEARTBEAT_KEY, now_iso(), HEARTBEAT_TTL)
    cache_set(SCHEDULE_KEY, next_runs, HEARTBEAT_TTL)


def pop_trigger(job_id: str) -> bool:
    """True se a API pediu para correr esta tarefa agora (e limpa o pedido)."""
    try:
        return bool(get_redis().delete(TRIGGER_PREFIX + job_id))
    except Exception:
        return False


# --- API ---------------------------------------------------------------------

def request_run(job_id: str) -> None:
    if job_id not in JOB_IDS:
        raise ValueError(job_id)
    cache_set(TRIGGER_PREFIX + job_id, now_iso(), 15 * 60)


def get_status() -> dict:
    heartbeat = cache_get(HEARTBEAT_KEY)
    schedule = cache_get(SCHEDULE_KEY) or {}
    jobs = []
    for job_id in JOB_IDS:
        status = cache_get(STATUS_PREFIX + job_id) or {}
        jobs.append({
            "id": job_id,
            "next_run": schedule.get(job_id),
            "last_run": status.get("last_run"),
            "last_status": status.get("last_status", "never"),
            "duration_s": status.get("duration_s"),
            "error": status.get("error"),
            "pending_trigger": cache_exists(TRIGGER_PREFIX + job_id),
        })
    return {"worker_alive": heartbeat is not None, "worker_heartbeat": heartbeat, "jobs": jobs}
