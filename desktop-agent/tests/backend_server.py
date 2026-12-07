import os
import sys
from pathlib import Path

os.environ.update(
    MONGO_URI="mongodb://test:27017",
    MONGO_DB="agent_tests",
    JWT_SECRET="x" * 48,
    EH_MODE="mock",
    ENVIRONMENT="development",
    POLL_INTERVAL_SECONDS="2",
    BOOTSTRAP_USERNAME="devuser",
    BOOTSTRAP_PASSWORD="correct-horse-battery",
    LOGIN_RATE_LIMIT_PER_MINUTE="5000",
    RATE_LIMIT_PER_MINUTE="100000",
    AGENT_COUNTDOWN_SECONDS="2",
    AGENT_CONFIRM_TIMEOUT_SECONDS="30",
    CORS_ORIGINS="http://localhost:5173",
)
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))

import uvicorn
from mongomock_motor import AsyncMongoMockClient

import app.database as database

database.AsyncIOMotorClient = lambda *a, **k: AsyncMongoMockClient()

from app.main import app

uvicorn.run(app, host="127.0.0.1", port=int(sys.argv[1]), log_level="warning")
