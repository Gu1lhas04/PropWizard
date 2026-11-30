from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import Wallet, User
from dependencies import get_current_user
from schemas import BalanceResponse

router = APIRouter(prefix="/wallet", tags=["Wallet"])


def get_or_create_wallet(db: Session, user_id: int):
    wallet = db.query(Wallet).filter(Wallet.user_id == user_id).first()
    if not wallet:
        wallet = Wallet(user_id=user_id, balance=1000.0)
        db.add(wallet)
        db.commit()
        db.refresh(wallet)
    return wallet

@router.get("/balance", response_model=BalanceResponse)
def get_balance(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    wallet = get_or_create_wallet(db, user.id)
    return {"balance": wallet.balance}

@router.post("/reset")
def reset_balance(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    wallet = get_or_create_wallet(db, user.id)
    wallet.balance = 1000.0
    db.commit()
    db.refresh(wallet)
    return {"balance": wallet.balance, "message": "Balance reset to 1000.0"}
