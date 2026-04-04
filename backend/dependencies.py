from fastapi import Request, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from utils.jwt_utils import verify_access_token
from models import User


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    """Extrai o utilizador autenticado a partir do cookie JWT."""
    token = request.cookies.get("token")
    if not token:
        raise HTTPException(status_code=401, detail="Não autenticado")

    payload = verify_access_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Token inválido ou expirado")

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=401, detail="Token inválido")

    user = db.query(User).filter(User.id == int(user_id)).first()
    if not user:
        raise HTTPException(status_code=401, detail="Utilizador não encontrado")

    return user


def require_premium(user: User = Depends(get_current_user)) -> User:
    if user.subscription_tier != "premium":
        raise HTTPException(status_code=403, detail="Esta funcionalidade requer plano Premium")
    return user
