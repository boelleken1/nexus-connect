import time

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import Field

from app.config import get_settings
from app.database import get_db
from app.middleware.auth import current_user
from app.schemas.schemas import StrictModel
from app.services import achievements as svc

router = APIRouter(prefix="/api", tags=["achievements"])
STARTED = time.time()


class FinalBody(StrictModel):
    code: str = Field(min_length=1, max_length=40)


class ProgressBody(StrictModel):
    key: str = Field(min_length=1, max_length=40)


async def snapshot(user_id: str) -> dict:
    db = get_db()
    return {"unlocked": await svc.unlocked(db, user_id), "themes": await svc.unlocked_themes(db, user_id)}


async def announce(request: Request, user_id: str, event: dict | None) -> None:
    if event:
        await request.app.state.hub.send_to_user(user_id, {"type": "achievement.unlocked", "data": event})


@router.get("/achievements")
async def list_achievements(user: dict = Depends(current_user)):
    return await snapshot(str(user["_id"]))


@router.post("/achievements/{achievement_id}/unlock")
async def unlock_achievement(achievement_id: str, request: Request, user: dict = Depends(current_user)):
    if achievement_id not in svc.CLIENT_UNLOCKABLE:
        raise HTTPException(status_code=403, detail="This achievement cannot be unlocked this way")
    user_id = str(user["_id"])
    event = await svc.unlock(get_db(), user_id, achievement_id)
    return {"newlyUnlocked": event is not None, "event": event, **await snapshot(user_id)}


@router.post("/achievements/progress")
async def progress(body: ProgressBody, request: Request, user: dict = Depends(current_user)):
    if body.key not in svc.PROGRESS_KEYS:
        raise HTTPException(status_code=422, detail="Unknown progress key")
    user_id = str(user["_id"])
    event = await svc.add_progress(get_db(), user_id, body.key)
    return {"newlyUnlocked": event is not None, "event": event, **await snapshot(user_id)}


@router.post("/achievements/final")
async def final_secret(body: FinalBody, user: dict = Depends(current_user)):
    db = get_db()
    user_id = str(user["_id"])
    got = await svc.unlocked(db, user_id)
    if not all(k in got for k in svc.FINAL_REQUIRES):
        raise HTTPException(status_code=403, detail="Collect the other achievements first")
    if not svc.final_code_ok(body.code):
        raise HTTPException(status_code=400, detail="That is not the code")
    event = await svc.unlock(db, user_id, "final_secret")
    return {"newlyUnlocked": event is not None, "event": event, **await snapshot(user_id)}


@router.get("/system/info")
async def system_info(request: Request, user: dict = Depends(current_user)):
    s = get_settings()
    db_ok = True
    try:
        await get_db().command("ping")
    except Exception:
        db_ok = False
    state = request.app.state
    return {
        "version": s.app_version,
        "uptimeSeconds": int(time.time() - STARTED),
        "modules": [
            {"name": "API", "active": True},
            {"name": "Realtime", "active": True},
            {"name": "Database", "active": db_ok},
            {"name": "Agent link", "active": state.agent_hub.users_online(str(user["_id"])) > 0},
        ],
        "status": "ok" if db_ok else "degraded",
        "realtimeConnections": state.hub.count,
    }
