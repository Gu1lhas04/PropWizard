"""Sessão longa com renovação, regras da password e limite de tentativas."""
from datetime import datetime, timedelta, timezone

import jwt

from routers.auth import hash_password
from utils.jwt_utils import JWT_SECRET


def _register(client, email="a@teste.pt", password="segredo123"):
    return client.post("/api/auth/email/register", json={"email": email, "password": password})


def _login(client, email="a@teste.pt", password="segredo123"):
    return client.post("/api/auth/email/login", json={"email": email, "password": password})


def test_password_curta_recusada(client):
    r = _register(client, password="1234567")
    assert r.status_code == 422
    assert "8 caracteres" in r.text


def test_password_vazia_recusada(client):
    assert _register(client, password="").status_code == 422


def test_password_gigante_nao_da_500(client, db, make_user):
    user = make_user(password=hash_password("segredo123"))
    assert _register(client, email="b@teste.pt", password="x" * 100).status_code == 422
    assert _login(client, email=user.email, password="x" * 100).status_code == 401


def test_cookie_de_sessao_dura_30_dias(client):
    _register(client)
    r = _login(client)
    cookie = r.headers["set-cookie"]
    assert "Max-Age=2592000" in cookie and "HttpOnly" in cookie


def _token(user_id, issued_ago):
    now = datetime.now(timezone.utc)
    return jwt.encode({"sub": str(user_id), "iat": now - issued_ago, "exp": now + timedelta(days=20)},
                      JWT_SECRET, algorithm="HS256")


def test_sessao_renovada_depois_de_um_dia(client, make_user):
    user = make_user()
    client.cookies.set("token", _token(user.id, timedelta(days=2)))
    r = client.get("/api/auth/me")
    assert r.status_code == 200
    assert "token=" in r.headers.get("set-cookie", "")


def test_sessao_recente_nao_e_renovada(client, make_user):
    user = make_user()
    client.cookies.set("token", _token(user.id, timedelta(hours=1)))
    r = client.get("/api/auth/me")
    assert "token=" not in r.headers.get("set-cookie", "")


def test_logout_nao_e_desfeito_pela_renovacao(client, make_user):
    user = make_user()
    client.cookies.set("token", _token(user.id, timedelta(days=2)))
    r = client.post("/api/auth/logout")
    cookies = r.headers.get_list("set-cookie")
    assert len(cookies) == 1 and 'token=""' in cookies[0]


def test_limite_de_tentativas_no_login(client, db, make_user):
    user = make_user(password=hash_password("segredo123"))
    for _ in range(10):
        assert _login(client, email=user.email, password="errada123").status_code == 401
    r = _login(client, email=user.email, password="segredo123")   # até a certa é travada
    assert r.status_code == 429
    assert "Retry-After" in r.headers


def test_login_certo_limpa_as_tentativas(client, db, make_user):
    user = make_user(password=hash_password("segredo123"))
    for _ in range(5):
        _login(client, email=user.email, password="errada123")
    assert _login(client, email=user.email, password="segredo123").status_code == 200
    for _ in range(9):
        assert _login(client, email=user.email, password="errada123").status_code == 401


def test_limite_de_registos_por_ip(client):
    for i in range(5):
        assert _register(client, email=f"c{i}@teste.pt").status_code == 200
    assert _register(client, email="c9@teste.pt").status_code == 429
