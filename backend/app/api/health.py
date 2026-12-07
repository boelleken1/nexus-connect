import time

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.database import get_db

router = APIRouter(tags=["health"])
STARTED = time.time()


@router.get("/health")
async def health():
    s = get_settings()
    return {
        "status": "ok",
        "app": s.app_name,
        "version": s.app_version,
        "environment": s.environment,
        "uptimeSeconds": int(time.time() - STARTED),
    }


@router.get("/health/database")
async def health_database():
    t0 = time.perf_counter()
    try:
        await get_db().command("ping")
    except Exception:
        return JSONResponse({"status": "error", "latencyMs": None}, status_code=503)
    return {"status": "ok", "latencyMs": round((time.perf_counter() - t0) * 1000, 1)}


@router.get("/health/eh")
async def health_eh(request: Request):
    info = request.app.state.eh.describe()
    return {"status": info["status"], "mode": info["mode"], "detail": info["detail"]}
