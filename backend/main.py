from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from auth_email import router as auth_email_router
from auth_google import router as auth_google_router
from auth_session import router as auth_session_router
from api.search import router as search_router
from players import router as players_router
from teams import router as teams_router
from database import init_db



@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: criar tabelas
    init_db()
    yield
    # Shutdown: cleanup se necessário

from routers import props
from routers import stats
from routers import safe_bets
from routers import live_scoreboard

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
app.include_router(props.router)
app.include_router(stats.router)
app.include_router(safe_bets.router)
app.include_router(live_scoreboard.router)

# Rotas de sessão (logout, /me)
app.include_router(auth_session_router)

# Rotas email/password
app.include_router(auth_email_router)

# Rotas Google OAuth
app.include_router(auth_google_router)


app.include_router(search_router)


from games import router as games_router

app.include_router(players_router)
app.include_router(teams_router)
app.include_router(games_router)