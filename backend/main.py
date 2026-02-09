from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from database import init_db

# Routers
from routers import auth
from routers import props
from routers import stats
from routers import safe_bets
from routers import live_scoreboard
from routers import games
from routers import players
from routers import teams
from api.search import router as search_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: criar tabelas
    init_db()
    yield
    # Shutdown: cleanup se necessário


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
app.include_router(safe_bets.router)
app.include_router(live_scoreboard.router)
app.include_router(games.router)
app.include_router(players.router)
app.include_router(teams.router)
app.include_router(search_router)
