from fastapi import APIRouter, Request, HTTPException, Depends
from fastapi.responses import RedirectResponse, JSONResponse
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from utils.jwt_utils import create_access_token, verify_access_token
from database import get_db
from models import User
from dependencies import effective_tier
import config
import bcrypt
import os

router = APIRouter(prefix="/api/auth", tags=["Auth"])

# =============================================================================
# CONFIGURAÇÕES GOOGLE OAUTH
# =============================================================================
GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID")
GOOGLE_CLIENT_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET")
REDIRECT_URI = os.environ.get(
    "GOOGLE_REDIRECT_URI", "http://localhost:8082/api/auth/google/callback"
)

CLIENT_CONFIG = None
if GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET:
    CLIENT_CONFIG = {
        "web": {
            "client_id": GOOGLE_CLIENT_ID,
            "client_secret": GOOGLE_CLIENT_SECRET,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": [REDIRECT_URI],
        }
    }

SCOPES = [
    "openid",
    "https://www.googleapis.com/auth/userinfo.email",
    "https://www.googleapis.com/auth/userinfo.profile"
]

# =============================================================================
# SCHEMAS (Email Auth)
# =============================================================================
class UserRegister(BaseModel):
    email: EmailStr
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

# =============================================================================
# FUNÇÕES AUXILIARES
# =============================================================================
def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode(), hashed.encode())

# =============================================================================
# GOOGLE AUTH ENDPOINTS
# =============================================================================
@router.get("/google")
def google_login():
    """Redireciona o utilizador para a página de login Google"""
    if not CLIENT_CONFIG:
        raise HTTPException(status_code=500, detail="Google OAuth não configurado")

    flow = Flow.from_client_config(CLIENT_CONFIG, scopes=SCOPES, redirect_uri=REDIRECT_URI)
    auth_url, _ = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="select_account"
    )
    return RedirectResponse(auth_url)

@router.get("/google/callback")
def google_callback(request: Request, db: Session = Depends(get_db)):
    if not CLIENT_CONFIG:
        raise HTTPException(status_code=500, detail="Google OAuth não configurado")

    flow = Flow.from_client_config(CLIENT_CONFIG, scopes=SCOPES, redirect_uri=REDIRECT_URI)
    flow.fetch_token(authorization_response=str(request.url))
    credentials = flow.credentials
    service = build("oauth2", "v2", credentials=credentials)
    user_info = service.userinfo().get().execute()

    email = user_info.get("email")

    if not email:
        raise HTTPException(status_code=400, detail="Não foi possível obter o email do Google.")

    # Verifica se o utilizador já existe
    user = db.query(User).filter(User.email == email).first()
    if not user:
        user = User(email=email, google_id=user_info.get("id"))
        db.add(user)
        db.commit()
        db.refresh(user)

    # Cria JWT com id do utilizador
    token = create_access_token({"sub": str(user.id)})

    # Redireciona e guarda cookie
    response = RedirectResponse(url=f"{config.FRONTEND_URL}/dashboard")
    response.set_cookie(key="token", value=token, httponly=True, secure=config.COOKIE_SECURE, samesite=config.COOKIE_SAMESITE)
    return response

# =============================================================================
# EMAIL AUTH ENDPOINTS
# =============================================================================
@router.post("/email/register")
def register(user: UserRegister, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == user.email).first():
        raise HTTPException(status_code=400, detail="Utilizador já existe")

    new_user = User(email=user.email, password=hash_password(user.password))
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return {"message": "Registo feito com sucesso!"}

@router.post("/email/login")
def login(user: UserLogin, db: Session = Depends(get_db)):
    db_user = db.query(User).filter(User.email == user.email).first()
    if not db_user or not db_user.password or not verify_password(user.password, db_user.password):
        raise HTTPException(status_code=401, detail="Email ou password inválidos")

    token = create_access_token({"sub": str(db_user.id)})

    response = JSONResponse(content={"id": db_user.id, "email": db_user.email})
    response.set_cookie(
        key="token",
        value=token,
        httponly=True,
        secure=config.COOKIE_SECURE,
        samesite=config.COOKIE_SAMESITE
    )
    return response

# =============================================================================
# SESSION ENDPOINTS
# =============================================================================
@router.post("/logout")
def logout(request: Request):
    """Logout do utilizador removendo o cookie HttpOnly 'token'."""
    response = JSONResponse({"message": "Logout realizado com sucesso!"})
    response.delete_cookie(
        key="token",
        httponly=True,
        secure=config.COOKIE_SECURE,
        samesite=config.COOKIE_SAMESITE
    )
    return response

@router.get("/me")
def get_me(request: Request, db: Session = Depends(get_db)):
    """Lê o cookie HttpOnly 'token' e retorna os dados do utilizador autenticado."""
    token = request.cookies.get("token")
    if not token:
        raise HTTPException(status_code=401, detail="Não autenticado")

    payload = verify_access_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Token inválido ou expirado")

    user = db.query(User).filter(User.id == int(payload.get("sub"))).first()
    if not user:
        raise HTTPException(status_code=401, detail="Utilizador não encontrado")

    return {
        "id": user.id,
        "email": user.email,
        "subscription_tier": effective_tier(user),
        "subscription_expires_at": user.subscription_expires_at.isoformat() if user.subscription_expires_at else None,
    }
