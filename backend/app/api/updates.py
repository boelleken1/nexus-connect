from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import Field

from app.config import get_settings
from app.database import get_db
from app.dependencies import client_ip
from app.middleware.auth import current_user, require_role
from app.schemas.schemas import StrictModel
from app.services import app_config, updates
from app.utils.audit import audit

router = APIRouter(tags=["updates"])


class UpdateSettings(StrictModel):
    repo: str | None = Field(default=None, max_length=160)


@router.get("/api/update")
async def update_status(_: dict = Depends(current_user)):
    repo = await app_config.get_update_repo(get_db())
    return await updates.check(repo, get_settings().app_version)


@router.get("/api/admin/update")
async def get_update_settings(_: dict = Depends(require_role("owner"))):
    return {"repo": await app_config.get_update_repo(get_db()), "current": get_settings().app_version}


@router.put("/api/admin/update")
async def put_update_settings(body: UpdateSettings, request: Request, user: dict = Depends(require_role("owner"))):
    db = get_db()
    try:
        repo = await app_config.save_update_repo(db, body.repo)
    except app_config.ConfigError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    updates.clear_cache()
    await audit(db, str(user["_id"]), "settings.update_repo", meta={"repo": repo}, ip=client_ip(request))
    return {"repo": repo, "current": get_settings().app_version}


@router.post("/api/admin/update/check")
async def check_now(_: dict = Depends(require_role("owner"))):
    repo = await app_config.get_update_repo(get_db())
    return await updates.check(repo, get_settings().app_version, force=True)
