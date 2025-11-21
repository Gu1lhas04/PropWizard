from fastapi import APIRouter, Request, HTTPException, Depends
from sqlalchemy.orm import Session
from fastapi.responses import RedirectResponse
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from utils.jwt_utils import create_access_token
from database import get_db 
import os
from models import User

router = APIRouter(prefix="/api/auth/google", tags=["Google Auth"])

# -----------------------------
# Configurações Google OAuth
# -----------------------------
GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID")
GOOGLE_CLIENT_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET")
REDIRECT_URI = os.environ.get(
    "GOOGLE_REDIRECT_URI", "http://localhost:8082/api/auth/google/callback"
)

if not GOOGLE_CLIENT_ID or not GOOGLE_CLIENT_SECRET:
    raise RuntimeError(
        "GOOGLE_CLIENT_ID e GOOGLE_CLIENT_SECRET precisam estar definidos nas variáveis de ambiente."
    )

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

# -----------------------------
# Endpoints
# -----------------------------
@router.get("/")
def google_login():
    """
    Redireciona o utilizador para a página de login Google
    """
    flow = Flow.from_client_config(CLIENT_CONFIG, scopes=SCOPES, redirect_uri=REDIRECT_URI)
    auth_url, _ = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="select_account"
    )
    return RedirectResponse(auth_url)

@router.get("/callback")
def google_callback(request: Request, db: Session = Depends(get_db)):
    flow = Flow.from_client_config(CLIENT_CONFIG, scopes=SCOPES, redirect_uri=REDIRECT_URI)
    flow.fetch_token(authorization_response=str(request.url))
    credentials = flow.credentials
    service = build("oauth2", "v2", credentials=credentials)
    user_info = service.userinfo().get().execute()
    
    email = user_info.get("email")
    name = user_info.get("name")
    
    if not email:
        raise HTTPException(status_code=400, detail="Não foi possível obter o email do Google.")

    # Verifica se o utilizador já existe
    user = db.query(User).filter(User.email == email).first()
    if not user:
        user = User(email=email, google_id=user_info.get("id"))  # guarda o google_id se quiser
        db.add(user)
        db.commit()
        db.refresh(user)

    # Cria JWT com id do utilizador
    token = create_access_token({"sub": str(user.id)})

    # Redireciona e guarda cookie
    response = RedirectResponse(url="http://localhost:5173/dashboard")
    response.set_cookie(key="token", value=token, httponly=True, secure=False, samesite="lax")
    return response