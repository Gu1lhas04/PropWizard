from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session
from models import User  # assumindo que tens models.py com classe User
from database import get_db  # função que cria sessão SQLAlchemy
from utils.jwt_utils import create_access_token
import bcrypt

router = APIRouter(prefix="/api/auth/email", tags=["Email Auth"])

# -----------------------------
# Schemas
# -----------------------------
class UserRegister(BaseModel):
    email: EmailStr
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

# -----------------------------
# Funções auxiliares
# -----------------------------
def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode(), hashed.encode())

# -----------------------------
# Endpoints
# -----------------------------
@router.post("/register")
def register(user: UserRegister, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == user.email).first():
        raise HTTPException(status_code=400, detail="Utilizador já existe")
    
    new_user = User(email=user.email, password=hash_password(user.password))
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return {"message": "Registo feito com sucesso!"}


@router.post("/login")
def login(user: UserLogin, db: Session = Depends(get_db)):
    db_user = db.query(User).filter(User.email == user.email).first()
    if not db_user or not verify_password(user.password, db_user.password):
        raise HTTPException(status_code=401, detail="Email ou password inválidos")
    
    token = create_access_token({"sub": user.email})
    
    response = JSONResponse(content={"message": "Login efetuado com sucesso"})
    response.set_cookie(
        key="token",
        value=token,
        httponly=True,
        secure=False,  # True se estiveres em HTTPS
        samesite="lax"
    )
    return response