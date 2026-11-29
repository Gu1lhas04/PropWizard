import logging
from datetime import datetime
from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.events import EVENT_JOB_EXECUTED, EVENT_JOB_ERROR

import config
from logging_setup import setup_logging
from dependencies import require_admin

# Routers
from routers import auth
from routers import props
from routers import stats
from routers import live_scoreboard
from routers import games
from routers import players
from routers import teams
from routers import wallet
from routers import bets
from routers import payments
from api.search import router as search_router

setup_logging()
logger = logging.getLogger(__name__)

scheduler = BackgroundScheduler()
_job_last_run: dict[str, str] = {}
_job_last_status: dict[str, str] = {}

def _job_listener(event):
    if event.job_id:
        _job_last_run[event.job_id] = datetime.now().isoformat()
        _job_last_status[event.job_id] = "error" if event.exception else "ok"


@asynccontextmanager
async def lifespan(app: FastAPI):
    # O esquema da BD é gerido pelo Alembic (python db_migrate.py), não aqui.

    # Grading job — every 5 minutes
    from routers.bets import run_grading_job
    scheduler.add_job(run_grading_job, "interval", minutes=5, id="grade_bets")

    # Gamelog refresh — every hour, only for teams that played recently
    # next_run_time=now() garante que corre logo no startup
    from services.nba_stats import run_gamelog_refresh_job
    scheduler.add_job(run_gamelog_refresh_job, "interval", hours=1, id="refresh_gamelogs", next_run_time=datetime.now())

    # Game scores backfill — every hour, fills null scores for past games
    from services.nba_schedule import run_scores_update_job, run_schedule_update_job
    scheduler.add_job(run_scores_update_job, "interval", hours=1, id="update_scores", next_run_time=datetime.now())

    # Schedule refresh — every 6h: fetches yesterday + next 7 days so recently-finished
    # games get status "Final" in DB (required by run_gamelog_refresh_job)
    scheduler.add_job(run_schedule_update_job, "interval", hours=6, id="update_schedule", next_run_time=datetime.now())

    # Props refresh via scraping — every 30 minutes
    from scripts.fetch_props import run_props_scrape_job
    scheduler.add_job(run_props_scrape_job, "interval", minutes=30, id="refresh_props")


    scheduler.add_listener(_job_listener, EVENT_JOB_EXECUTED | EVENT_JOB_ERROR)
    scheduler.start()
    logger.info("Schedulers iniciados: grading (5min), props refresh (30min), gamelog/scores refresh (1h), schedule (6h)")

    yield

    # Shutdown: stop scheduler
    scheduler.shutdown(wait=False)


app = FastAPI(lifespan=lifespan)


@app.post("/admin/refresh-gamelogs", tags=["Admin"], dependencies=[Depends(require_admin)])
def trigger_gamelog_refresh():
    """Manually trigger the gamelog refresh job (runs synchronously, may take a minute)."""
    from services.nba_stats import run_gamelog_refresh_job
    run_gamelog_refresh_job()
    return {"status": "done"}


@app.post("/admin/refresh-schedule", tags=["Admin"], dependencies=[Depends(require_admin)])
def trigger_schedule_refresh():
    """Manually trigger schedule update (yesterday + next 7 days) and gamelog refresh."""
    from services.nba_schedule import run_schedule_update_job
    from services.nba_stats import run_gamelog_refresh_job
    run_schedule_update_job()
    run_gamelog_refresh_job()
    return {"status": "done"}


@app.get("/admin/jobs", tags=["Admin"], dependencies=[Depends(require_admin)])
def get_jobs_status():
    """Estado actual dos scheduled jobs (APScheduler)."""
    jobs = []
    for job in scheduler.get_jobs():
        jobs.append({
            "id": job.id,
            "next_run": job.next_run_time.isoformat() if job.next_run_time else None,
            "last_run": _job_last_run.get(job.id),
            "last_status": _job_last_status.get(job.id, "never"),
            "trigger": str(job.trigger),
        })
    return {"scheduler_running": scheduler.running, "jobs": jobs}

# Configuração do CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,  # definido em CORS_ORIGINS / FRONTEND_URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Routers
app.include_router(auth.router)
app.include_router(props.router)
app.include_router(stats.router)
app.include_router(live_scoreboard.router)
app.include_router(games.router)
app.include_router(players.router)
app.include_router(teams.router)
app.include_router(search_router)
app.include_router(wallet.router)
app.include_router(bets.router)
app.include_router(payments.router)
