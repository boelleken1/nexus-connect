import os

os.environ.update(
    MONGO_URI="mongodb://test:27017",
    MONGO_DB="nexus_test",
    JWT_SECRET="t" * 48,
    ENVIRONMENT="development",
    BOOTSTRAP_USERNAME="devuser",
    BOOTSTRAP_PASSWORD="correct-horse-battery",
    LOGIN_RATE_LIMIT_PER_MINUTE="10",
    AGENT_COUNTDOWN_SECONDS="2",
    CORS_ORIGINS="http://localhost:5173",
    GOOGLE_CLIENT_ID="test-google-client",
)

import pytest
from mongomock_motor import AsyncMongoMockClient

import app.database as database


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setattr(database, "AsyncIOMotorClient", lambda *a, **k: AsyncMongoMockClient())
    from fastapi.testclient import TestClient

    from app.main import app
    from app.middleware.security import limiter

    limiter.clear()
    with TestClient(app, headers={"user-agent": "NexusConnectApp/test"}) as c:
        yield c


@pytest.fixture()
def shared_empty(monkeypatch):
    monkeypatch.setattr(database, "AsyncIOMotorClient", lambda *a, **k: AsyncMongoMockClient())
    from fastapi.testclient import TestClient

    from app.config import get_settings
    from app.main import app
    from app.middleware.security import limiter

    settings = get_settings()
    monkeypatch.setattr(settings, "bootstrap_username", None)
    monkeypatch.setattr(settings, "bootstrap_password", None)
    limiter.clear()
    with TestClient(app, headers={"user-agent": "NexusConnectApp/test"}) as c:
        yield c
