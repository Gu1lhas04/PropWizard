from datetime import datetime, timedelta, timezone

import jwt

import models
from dependencies import is_premium
from utils.jwt_utils import JWT_SECRET


def test_registo_e_login(client):
    r = client.post("/api/auth/email/register", json={"email": "novo@teste.pt", "password": "segredo123"})
    assert r.status_code == 200
    assert client.post("/api/auth/email/register", json={"email": "novo@teste.pt", "password": "outra-password"}).status_code == 400

    assert client.post("/api/auth/email/login", json={"email": "novo@teste.pt", "password": "errada"}).status_code == 401

    r = client.post("/api/auth/email/login", json={"email": "novo@teste.pt", "password": "segredo123"})
    assert r.status_code == 200
    assert "token" in r.cookies

    me = client.get("/api/auth/me")
    assert me.status_code == 200
    assert me.json()["email"] == "novo@teste.pt"
    assert me.json()["subscription_tier"] == "free"


def test_login_conta_so_google(client, make_user, db):
    user = make_user(password=None)
    r = client.post("/api/auth/email/login", json={"email": user.email, "password": "qualquer"})
    assert r.status_code == 401


def test_token_expirado(client, make_user):
    user = make_user()
    expired = jwt.encode(
        {"sub": str(user.id), "exp": datetime.now(timezone.utc) - timedelta(minutes=1)},
        JWT_SECRET, algorithm="HS256",
    )
    client.cookies.set("token", expired)
    assert client.get("/api/auth/me").status_code == 401


def test_token_forjado(client, make_user):
    user = make_user()
    client.cookies.set("token", jwt.encode({"sub": str(user.id)}, "outro-segredo-" + "y" * 40, algorithm="HS256"))
    assert client.get("/wallet/balance").status_code == 401


def test_premium_expira():
    u = models.User(subscription_tier="premium")
    assert is_premium(u)  # sem data = ativo
    u.subscription_expires_at = datetime.now(timezone.utc) + timedelta(days=2)
    assert is_premium(u)
    u.subscription_expires_at = datetime.now(timezone.utc) - timedelta(days=3)
    assert not is_premium(u)
    u.subscription_tier = "free"
    u.subscription_expires_at = None
    assert not is_premium(u)


def test_me_mostra_tier_efetivo(make_user, login):
    user = make_user(tier="premium", expires_at=datetime.now(timezone.utc) - timedelta(days=5))
    client = login(user)
    assert client.get("/api/auth/me").json()["subscription_tier"] == "free"


def test_props_analysis_exige_sessao(client, make_user, login):
    assert client.get("/props/analysis").status_code == 401
    login(make_user(tier="free"))
    # sem Premium: só a amostra grátis (aqui vazia, porque não há props)
    assert client.get("/props/analysis").json() == []


def test_admin_exige_chave(client):
    assert client.get("/admin/jobs").status_code == 403
    assert client.get("/admin/jobs", headers={"X-Admin-Key": "errada"}).status_code == 403
    assert client.get("/admin/jobs", headers={"X-Admin-Key": "test-admin-key"}).status_code == 200
