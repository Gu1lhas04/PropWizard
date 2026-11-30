"""Fixtures partilhadas dos testes.

Por defeito usa SQLite. Para testar contra Postgres (como no CI):
    TEST_DATABASE_URL=postgresql://postgres:postgres@localhost:5432/appdb_test pytest
"""
import os
import sys
import tempfile
from datetime import datetime, timedelta, timezone

import pytest

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BACKEND_DIR)

# Variáveis de ambiente ANTES de importar a aplicação
_sqlite_path = os.path.join(tempfile.gettempdir(), "propwizard_test.db")
os.environ["DATABASE_URL"] = os.getenv("TEST_DATABASE_URL", f"sqlite:///{_sqlite_path}")
os.environ["JWT_SECRET"] = "test-secret-" + "x" * 40
os.environ["ADMIN_API_KEY"] = "test-admin-key"
os.environ["STRIPE_WEBHOOK_SECRET"] = "whsec_test"
# Os dados de teste são da época 2025-26 — fixar para os testes não dependerem da data de hoje
os.environ["NBA_SEASON"] = "2025-26"

import cache  # noqa: E402
import database  # noqa: E402
import models  # noqa: E402
from utils.jwt_utils import create_access_token  # noqa: E402


class FakeRedis:
    """Substituto mínimo do Redis em memória (sem TTL real)."""

    def __init__(self):
        self.store = {}

    def get(self, key):
        return self.store.get(key)

    def set(self, key, value, ex=None, nx=False):
        if nx and key in self.store:
            return None
        self.store[key] = value
        return True

    def setex(self, key, ttl, value):
        self.store[key] = value

    def delete(self, *keys):
        return sum(1 for k in keys if self.store.pop(k, None) is not None)

    def exists(self, key):
        return int(key in self.store)

    def incr(self, key):
        self.store[key] = int(self.store.get(key, 0)) + 1
        return self.store[key]

    def expire(self, key, seconds):
        return True

    def ttl(self, key):
        return 600

    def rpush(self, key, value):
        self.store.setdefault(key, [])
        self.store[key].append(value)
        return len(self.store[key])

    def lpop(self, key):
        items = self.store.get(key) or []
        return items.pop(0) if items else None

    def llen(self, key):
        return len(self.store.get(key) or [])

    def keys(self, pattern):
        import fnmatch
        return [k for k in self.store if fnmatch.fnmatch(k, pattern)]


@pytest.fixture(scope="session", autouse=True)
def _schema():
    database.Base.metadata.drop_all(database.engine)
    database.Base.metadata.create_all(database.engine)
    yield
    database.Base.metadata.drop_all(database.engine)


@pytest.fixture(autouse=True)
def fake_redis(monkeypatch):
    fake = FakeRedis()
    monkeypatch.setattr(cache, "_client", fake)
    return fake


@pytest.fixture
def db():
    session = database.SessionLocal()
    yield session
    session.rollback()
    session.close()
    # limpar todas as tabelas entre testes
    with database.engine.begin() as conn:
        for table in reversed(database.Base.metadata.sorted_tables):
            conn.execute(table.delete())


@pytest.fixture
def app():
    from main import app as fastapi_app
    return fastapi_app


@pytest.fixture
def client(app):
    from fastapi.testclient import TestClient
    # sem "with": não corre eventos de arranque
    return TestClient(app)


@pytest.fixture
def make_user(db):
    counter = {"n": 0}

    def _make(balance=1000.0, tier="free", expires_at=None, password=None):
        counter["n"] += 1
        user = models.User(
            email=f"user{counter['n']}@teste.pt",
            password=password,
            subscription_tier=tier,
            subscription_expires_at=expires_at,
        )
        db.add(user)
        db.flush()
        db.add(models.Wallet(user_id=user.id, balance=balance))
        db.commit()
        return user

    return _make


@pytest.fixture
def login(client):
    def _login(user):
        client.cookies.set("token", create_access_token({"sub": str(user.id)}))
        return client
    return _login


@pytest.fixture
def player(db):
    p = models.Player(id=2544, name="LeBron James")
    db.add(p)
    db.commit()
    return p


@pytest.fixture
def future_game(db):
    tomorrow = datetime.now(timezone.utc) + timedelta(days=1)
    g = models.Game(nba_game_id="0022600001", game_date=tomorrow.replace(tzinfo=None), status="7:30 pm ET")
    db.add(g)
    db.commit()
    return g
