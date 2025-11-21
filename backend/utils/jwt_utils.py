from datetime import datetime, timedelta
import jwt
import os

JWT_SECRET = os.environ.get("JWT_SECRET", " ")
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_MINUTES = 60  # ou o valor que desejares

def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=JWT_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, JWT_SECRET, algorithm=JWT_ALGORITHM)

def verify_access_token(token: str):
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload
    except Exception:
        return None