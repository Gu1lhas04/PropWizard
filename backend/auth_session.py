from fastapi import APIRouter, Depends, HTTPException, Request, Header
from fastapi.responses import JSONResponse
from utils.jwt_utils import verify_access_token  # importa a função de validação do JWT

router = APIRouter(prefix="/api/auth", tags=["Auth"])

# -----------------------------
# Logout endpoint genérico
# -----------------------------
@router.post("/logout")
def logout(request: Request):
    """
    Logout do utilizador removendo o cookie HttpOnly 'token'.
    """
    response = JSONResponse({"message": "Logout realizado com sucesso!"})
    # Remove cookie
    response.delete_cookie(
        key="token",
        httponly=True,
        secure=False,   # True se estiveres em HTTPS
        samesite="lax"
    )
    return response

# -----------------------------
# Endpoint para obter utilizador atual
# -----------------------------
@router.get("/me")
def get_current_user(request: Request):
    """
    Lê o cookie HttpOnly 'token' e retorna o email do utilizador autenticado.
    """
    token = request.cookies.get("token")  # lê cookie HttpOnly
    if not token:
        raise HTTPException(status_code=401, detail="Não autenticado")
    
    payload = verify_access_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Token inválido ou expirado")
    
    return {"email": payload.get("sub")}
