<<<<<<< HEAD
from fastapi import APIRouter, Depends, HTTPException
=======
from fastapi import APIRouter, Depends
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d

from app.database import get_db
from app.middleware.auth import current_user
from app.schemas.schemas import SettingsPatch
<<<<<<< HEAD
from app.services import achievements as achievement_service
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d

router = APIRouter(prefix="/api/settings", tags=["settings"])

DEFAULTS = {
    "notifications": {"toasts": True, "failuresOnly": False},
<<<<<<< HEAD
    "appearance": {"compact": False, "reducedMotion": False, "skin": "normal"},
=======
    "appearance": {"compact": False, "reducedMotion": False},
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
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
<<<<<<< HEAD
    wanted = body.appearance.skin if body.appearance else None
    if wanted is not None and wanted not in await achievement_service.unlocked_themes(get_db(), str(user["_id"])):
        raise HTTPException(status_code=403, detail="That theme is still locked")
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    for group, values in body.model_dump(exclude_unset=True, exclude_none=True).items():
        for key, value in values.items():
            updates[f"{group}.{key}"] = value
    col = get_db().settings
    if updates:
        await col.update_one({"userId": str(user["_id"])}, {"$set": updates}, upsert=True)
    return merged(await col.find_one({"userId": str(user["_id"])}))
