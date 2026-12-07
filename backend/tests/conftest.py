import os

os.environ.update(
    MONGO_URI="mongodb://test:27017",
    MONGO_DB="nexus_test",
    JWT_SECRET="t" * 48,
    EH_MODE="mock",
    ENVIRONMENT="development",
    POLL_INTERVAL_SECONDS="2",
    BOOTSTRAP_USERNAME="devuser",
    BOOTSTRAP_PASSWORD="correct-horse-battery",
    LOGIN_RATE_LIMIT_PER_MINUTE="10",
    AGENT_COUNTDOWN_SECONDS="2",
    CORS_ORIGINS="http://localhost:5173",
    GOOGLE_CLIENT_ID="test-google-client",
    APPLE_CLIENT_ID="test.apple.client",
    APPLE_REDIRECT_URI="https://nexus.example/auth/apple",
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
    with TestClient(app) as c:
        yield c
