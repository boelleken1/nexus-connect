import asyncio
import logging
import time
from contextlib import asynccontextmanager, suppress
from datetime import datetime, timezone

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import admin, agent, auth, broadcasts, health, history, presets, updates as updates_api
from app.api import setup as setup_api
from app.api import settings as settings_api
from app.config import Settings, get_settings
from app.database import close_db, ensure_indexes, get_db, init_db
from app.middleware.security import RateLimitMiddleware, security_headers
from app.services import app_config
from app.services.agent_service import AgentService
from app.services.broadcast_service import BroadcastService
from app.static import find_web_dir, mount_frontend
from app.utils.logging import setup_logging
from app.utils.security import hash_password
from app.websocket.agent_manager import AgentHub
from app.websocket.manager import ConnectionManager
from app.websocket.routes import router as ws_router

settings = get_settings()
logger = logging.getLogger("nexus.main")
api_logger = logging.getLogger("nexus.api")


async def bootstrap_user(db, cfg: Settings) -> None:
    if await db.users.count_documents({}, limit=1):
        return
    if not (cfg.bootstrap_username and cfg.bootstrap_password):
        logger.warning("No users exist and BOOTSTRAP_USERNAME/BOOTSTRAP_PASSWORD are not set")
        return
    await db.users.insert_one(
        {
            "username": cfg.bootstrap_username,
            "usernameLower": cfg.bootstrap_username.lower(),
            "passwordHash": await hash_password(cfg.bootstrap_password),
            "role": "owner",
            "emailVerified": True,
            "hasPassword": True,
            "identities": [],
            "disabled": False,
            "createdAt": datetime.now(timezone.utc),
            "lastLoginAt": None,
        }
    )
    logger.info("Created bootstrap owner account '%s'", cfg.bootstrap_username)


async def run_janitor(agents: AgentService) -> None:
    while True:
        await asyncio.sleep(5)
        try:
            await agents.janitor()
        except Exception:
            logger.exception("Agent janitor failed")


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging(settings.log_level)
    init_db(settings)
    db = get_db()
    await ensure_indexes(db)
    await app_config.ensure_secret(db, settings)
    await bootstrap_user(db, settings)
    await db.users.update_many({"role": "developer"}, {"$set": {"role": "owner"}})
    hub = ConnectionManager()
    agent_hub = AgentHub()
    agent_service = AgentService(db, hub, agent_hub, settings)
    broadcast_service = BroadcastService(db, hub, agent_service)
    agent_service.attach(broadcast_service)
    app.state.hub = hub
    app.state.agent_hub = agent_hub
    app.state.agents = agent_service
    app.state.broadcasts = broadcast_service
    await broadcast_service.recover_interrupted()
    janitor = asyncio.create_task(run_janitor(agent_service))
    logger.info("%s %s started (env=%s)", settings.app_name, settings.app_version, settings.environment)
    try:
        yield
    finally:
        janitor.cancel()
        with suppress(asyncio.CancelledError):
            await janitor
        await close_db()


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    lifespan=lifespan,
    docs_url=None if settings.is_production else "/docs",
    redoc_url=None,
    openapi_url=None if settings.is_production else "/openapi.json",
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        api_logger.exception("%s %s failed", request.method, request.url.path)
        return JSONResponse({"detail": "Internal server error"}, status_code=500)
    if not request.url.path.startswith("/health"):
        api_logger.info("%s %s %d %.0fms", request.method, request.url.path, response.status_code, (time.perf_counter() - start) * 1000)
    return response


app.middleware("http")(security_headers)
app.add_middleware(
    RateLimitMiddleware,
    general=settings.rate_limit_per_minute,
    login=settings.login_rate_limit_per_minute,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_list,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

for module in (health, auth, setup_api, admin, broadcasts, presets, history, settings_api, agent, updates_api):
    app.include_router(module.router)
app.include_router(agent.web_router)
app.include_router(ws_router)

web_dir = find_web_dir()
if web_dir is not None:
    mount_frontend(app, web_dir)
