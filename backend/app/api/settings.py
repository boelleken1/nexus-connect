from fastapi import APIRouter, Depends

from app.database import get_db
from app.middleware.auth import current_user
from app.schemas.schemas import SettingsPatch

router = APIRouter(prefix="/api/settings", tags=["settings"])

DEFAULTS = {
    "notifications": {"toasts": True, "failuresOnly": False},
    "appearance": {"compact": False, "reducedMotion": False},
}


def merged(doc: dict | None) -> dict:
    out = {k: dict(v) for k, v in DEFAULTS.items()}
    if doc:
        for group in out:
            out[group].update({k: v for k, v in doc.get(group, {}).items() if k in out[group]})
    return out


@router.get("")
async def get_settings_route(user: dict = Depends(current_user)):
    return merged(await get_db().settings.find_one({"userId": str(user["_id"])}))


@router.patch("")
async def patch_settings(body: SettingsPatch, user: dict = Depends(current_user)):
    updates = {}
    for group, values in body.model_dump(exclude_unset=True, exclude_none=True).items():
        for key, value in values.items():
            updates[f"{group}.{key}"] = value
    col = get_db().settings
    if updates:
        await col.update_one({"userId": str(user["_id"])}, {"$set": updates}, upsert=True)
    return merged(await col.find_one({"userId": str(user["_id"])}))
