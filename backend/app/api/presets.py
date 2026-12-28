from fastapi import APIRouter, Depends, HTTPException, Request

from app.database import get_db
from app.dependencies import client_ip
from app.middleware.auth import current_user, require_role
from app.models.constants import ROLE_RANK
from app.schemas.schemas import PresetCreate
from app.utils.audit import audit
from app.utils.mongo import public, to_oid
from datetime import datetime, timezone

router = APIRouter(prefix="/api/presets", tags=["presets"])


@router.get("")
async def list_presets(_: dict = Depends(current_user)):
    docs = await get_db().presets.find({}).sort("title", 1).to_list(200)
    return [public(d) for d in docs]


@router.post("", status_code=201)
<<<<<<< HEAD
async def create_preset(body: PresetCreate, request: Request, user: dict = Depends(require_role("user"))):
=======
async def create_preset(body: PresetCreate, request: Request, user: dict = Depends(require_role("broadcaster"))):
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    db = get_db()
    if await db.presets.count_documents({}) >= 200:
        raise HTTPException(status_code=409, detail="You have too many saved broadcasts. Remove some first")
    doc = {
        "title": body.title,
        "message": body.message,
        "createdBy": str(user["_id"]),
        "createdByName": user["username"],
        "createdAt": datetime.now(timezone.utc),
    }
    res = await db.presets.insert_one(doc)
    doc["_id"] = res.inserted_id
    await audit(db, str(user["_id"]), "preset.create", str(res.inserted_id), ip=client_ip(request))
    return public(doc)


@router.delete("/{preset_id}", status_code=204)
<<<<<<< HEAD
async def delete_preset(preset_id: str, request: Request, user: dict = Depends(require_role("user"))):
=======
async def delete_preset(preset_id: str, request: Request, user: dict = Depends(require_role("broadcaster"))):
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    db = get_db()
    doc = await db.presets.find_one({"_id": to_oid(preset_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="Not found")
<<<<<<< HEAD
    if doc["createdBy"] != str(user["_id"]) and ROLE_RANK[user["role"]] < ROLE_RANK["owner"]:
=======
    if doc["createdBy"] != str(user["_id"]) and ROLE_RANK[user["role"]] < ROLE_RANK["admin"]:
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
        raise HTTPException(status_code=403, detail="Only the creator or an admin can remove this")
    await db.presets.delete_one({"_id": doc["_id"]})
    await audit(db, str(user["_id"]), "preset.delete", preset_id, ip=client_ip(request))
