import logging
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

import config
import jobs
from logging_setup import setup_logging
from dependencies import require_admin
from database import get_db
from sqlalchemy.orm import Session
from services.errors import ServiceError
from utils.session import SESSION_COOKIE, set_session_cookie, user_id_needing_refresh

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
from routers import rankings
from routers import telegram
from routers import leagues as leagues_router
from api.search import router as search_router

setup_logging()
logger = logging.getLogger(__name__)

# As tarefas agendadas correm no worker (worker.py), não na API.
app = FastAPI(title="PropWizard API")


@app.middleware("http")
async def refresh_session(request: Request, call_next):
    """Renova a sessão (no máximo 1x/dia) enquanto o utilizador usa o site."""
    response = await call_next(request)
    if (
        response.status_code < 400
        and request.url.path != "/api/auth/logout"
        and b"token=" not in b"".join(v for k, v in response.raw_headers if k.lower() == b"set-cookie")
    ):
        user_id = user_id_needing_refresh(request.cookies.get(SESSION_COOKIE))
        if user_id is not None:
            set_session_cookie(response, user_id)
    return response


@app.exception_handler(ServiceError)
async def service_error_handler(request: Request, exc: ServiceError):
    """Erros de domínio dos services -> mesmo formato JSON do HTTPException."""
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


@app.get("/health", tags=["Admin"])
def health():
    return {"status": "ok"}


@app.post("/admin/refresh-gamelogs", tags=["Admin"], status_code=202, dependencies=[Depends(require_admin)])
def trigger_gamelog_refresh():
    """Pede ao worker para atualizar os gamelogs agora."""
    jobs.request_run("refresh_gamelogs")
    return {"status": "scheduled", "jobs": ["refresh_gamelogs"]}


@app.post("/admin/refresh-schedule", tags=["Admin"], status_code=202, dependencies=[Depends(require_admin)])
def trigger_schedule_refresh():
    """Pede ao worker para atualizar o calendário (ontem + 7 dias) e os gamelogs."""
    jobs.request_run("update_schedule")
    jobs.request_run("refresh_gamelogs")
    return {"status": "scheduled", "jobs": ["update_schedule", "refresh_gamelogs"]}


@app.post("/admin/jobs/{job_id}/run", tags=["Admin"], status_code=202, dependencies=[Depends(require_admin)])
def trigger_job(job_id: str):
    """Pede ao worker para correr qualquer tarefa agora."""
    try:
        jobs.request_run(job_id)
    except ValueError:
        raise HTTPException(status_code=404, detail="Tarefa desconhecida")
    return {"status": "scheduled", "jobs": [job_id]}


@app.get("/admin/history", tags=["Admin"], dependencies=[Depends(require_admin)])
def get_history_stats(db: Session = Depends(get_db)):
    """Quanto histórico de linhas e de estados de jogadores já foi recolhido."""
    from services.history_tracking import history_stats
    return history_stats(db)


@app.get("/admin/jobs", tags=["Admin"], dependencies=[Depends(require_admin)])
def get_jobs_status():
    """Estado das tarefas do worker (lido do Redis)."""
    return jobs.get_status()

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
app.include_router(rankings.router)
app.include_router(telegram.router)
app.include_router(leagues_router.router)
