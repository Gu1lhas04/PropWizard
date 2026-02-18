import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from apscheduler.schedulers.background import BackgroundScheduler

from database import init_db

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
from api.search import router as search_router

logger = logging.getLogger(__name__)

scheduler = BackgroundScheduler()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: criar tabelas
    init_db()

    # Start background grading scheduler (every 5 minutes)
    from routers.bets import run_grading_job
    scheduler.add_job(run_grading_job, "interval", minutes=5, id="grade_bets")
    scheduler.start()
    logger.info("Background grading scheduler started (every 5 minutes)")

    yield

    # Shutdown: stop scheduler
    scheduler.shutdown(wait=False)


app = FastAPI(lifespan=lifespan)

# Configuração do CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # URL do frontend React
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
