"""Configuração da aplicação lida a partir de variáveis de ambiente."""
import os

from dotenv import load_dotenv

load_dotenv(dotenv_path="../.env")
load_dotenv()


def _bool_env(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in ("1", "true", "yes", "on")


APP_ENV = os.getenv("APP_ENV", "development").strip().lower()
IS_PRODUCTION = APP_ENV == "production"

# URL público do frontend (redirects do OAuth, Stripe, etc.)
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173").rstrip("/")

# Origens permitidas pelo CORS, separadas por vírgula. Por defeito só o FRONTEND_URL.
CORS_ORIGINS = [
    origin.strip().rstrip("/")
    for origin in os.getenv("CORS_ORIGINS", FRONTEND_URL).split(",")
    if origin.strip()
]

# Cookies só por HTTPS — obrigatório em produção.
COOKIE_SECURE = _bool_env("COOKIE_SECURE", default=IS_PRODUCTION)
COOKIE_SAMESITE = os.getenv("COOKIE_SAMESITE", "lax").strip().lower()

# Chave para os endpoints /admin/* (header X-Admin-Key). Se vazia, os endpoints ficam desativados.
ADMIN_API_KEY = os.getenv("ADMIN_API_KEY", "").strip()

# Margem após o fim do período pago antes de retirar o Premium
# (o webhook de renovação do Stripe pode chegar com algum atraso).
PREMIUM_GRACE_HOURS = int(os.getenv("PREMIUM_GRACE_HOURS", "24"))

# pt-odds-api (scrapers das casas de apostas) — fonte das linhas de props da NBA.
# Ex: http://localhost:8002 (uvicorn pt_odds_api.api:app --port 8002). Se vazio, o worker usa o scraper antigo do covers.com.
PT_ODDS_URL = os.getenv("PT_ODDS_URL", "").strip().rstrip("/")

# Alertas no Telegram: token e nome do bot criados no @BotFather. Sem token, os alertas ficam desligados.
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_BOT_USERNAME = os.getenv("TELEGRAM_BOT_USERNAME", "").strip().lstrip("@")
