from urllib.parse import parse_qs, urlparse

import pytest

import models
from routers import auth


class FakeFlow:
    instances = []

    def __init__(self, **kwargs):
        self.kwargs = kwargs
        self.code_verifier = kwargs.get("code_verifier") or "verificador-pkce"
        self.credentials = object()
        self.fetched = None
        FakeFlow.instances.append(self)

    @classmethod
    def from_client_config(cls, config, scopes, redirect_uri, **kwargs):
        return cls(**kwargs)

    def authorization_url(self, **kwargs):
        return "https://accounts.google.com/o/oauth2/auth?state=estado123", "estado123"

    def fetch_token(self, authorization_response):
        self.fetched = authorization_response


class FakeService:
    def __init__(self, info):
        self.info = info

    def userinfo(self):
        return self

    def get(self):
        return self

    def execute(self):
        return self.info


@pytest.fixture
def google(monkeypatch):
    FakeFlow.instances.clear()
    info = {"email": "google@teste.pt", "id": "g-1", "verified_email": True}
    monkeypatch.setattr(auth, "CLIENT_CONFIG", {"web": {}})
    monkeypatch.setattr(auth, "Flow", FakeFlow)
    monkeypatch.setattr(auth, "build", lambda *a, **kw: FakeService(info))
    return info


def test_login_guarda_state_e_verifier(client, google):
    r = client.get("/api/auth/google", follow_redirects=False)
    assert r.status_code == 307
    assert r.cookies.get("oauth_state") == "estado123"
    assert r.cookies.get("oauth_cv") == "verificador-pkce"


def test_callback_sem_state_rejeitado(client, google):
    r = client.get("/api/auth/google/callback?state=estado123&code=abc", follow_redirects=False)
    assert r.status_code == 400


def test_callback_state_diferente_rejeitado(client, google):
    client.cookies.set("oauth_state", "estado123", path="/api/auth/google")
    r = client.get("/api/auth/google/callback?state=atacante&code=abc", follow_redirects=False)
    assert r.status_code == 400


def test_callback_valido_cria_user_e_usa_verifier(client, db, google):
    client.get("/api/auth/google", follow_redirects=False)  # define os cookies
    r = client.get("/api/auth/google/callback?state=estado123&code=abc", follow_redirects=False)
    assert r.status_code == 307
    assert r.headers["location"].endswith("/dashboard")
    assert "token" in r.cookies
    callback_flow = FakeFlow.instances[-1]
    assert callback_flow.kwargs["code_verifier"] == "verificador-pkce"
    assert callback_flow.kwargs["state"] == "estado123"
    assert db.query(models.User).filter_by(email="google@teste.pt").one().google_id == "g-1"


def test_email_nao_verificado_rejeitado(client, google):
    google["verified_email"] = False
    client.get("/api/auth/google", follow_redirects=False)
    r = client.get("/api/auth/google/callback?state=estado123&code=abc", follow_redirects=False)
    assert r.status_code == 400
