import os
import tempfile

# Ayarlar uygulama yüklenmeden önce verilmeli. Testler gerçek veritabanına dokunmaz.
os.environ["SECRET_KEY"] = "yalnizca-testlerde-kullanilan-anahtar-0123456789"
os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/test.db"
os.environ["PRODUCTION"] = "false"
os.environ["CACHE_ENABLED"] = "true"

import pytest
from fastapi.testclient import TestClient

from app import cache
from app.database import Base, engine
from app.main import app
from app.security import limiter


@pytest.fixture(autouse=True)
def clean_state():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    cache.clear()
    limiter.reset()


@pytest.fixture
def new_client():
    return lambda: TestClient(app, follow_redirects=False)


@pytest.fixture
def client(new_client):
    return new_client()


@pytest.fixture
def user(new_client):
    """Giriş yapmış kullanıcı üretir."""

    def create(name: str) -> TestClient:
        c = new_client()
        assert c.post("/api/register", json=account(name)).status_code == 201
        return c

    return create


def account(name: str, password: str = "dogru-sifre-1") -> dict[str, str]:
    return {"username": name, "password": password}
