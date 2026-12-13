import re
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from app.database import get_db
from app.dependencies import client_ip, get_broadcasts
from app.middleware.auth import current_user, require_role
from app.models.constants import ROLE_RANK
from app.schemas.schemas import BroadcastCreate
from app.utils.audit import audit
from app.utils.mongo import public

router = APIRouter(prefix="/api/broadcasts", tags=["broadcasts"])

Status = Literal["pending", "countdown", "prepared", "sent", "failed", "cancelled"]


def build_query(status: str | None = None, sender_id: str | None = None, search: str | None = None) -> dict:
    query: dict = {}
    if status:
        query["status"] = status
    if sender_id:
        query["senderId"] = sender_id
    if search:
        query["message"] = {"$regex": re.escape(search[:100]), "$options": "i"}
    return query


@router.get("")
async def list_broadcasts(
    status: Status | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    _: dict = Depends(current_user),
):
    docs = await get_db().broadcasts.find(build_query(status)).sort("createdAt", -1).to_list(limit)
    return [public(d) for d in docs]


@router.post("", status_code=201)
async def create_broadcast(
    body: BroadcastCreate,
    request: Request,
    user: dict = Depends(require_role("broadcaster")),
    svc=Depends(get_broadcasts),
):
    doc = await svc.create(user, body.message)
    await audit(get_db(), str(user["_id"]), "broadcast.create", str(doc["_id"]), ip=client_ip(request))
    return public(doc)


@router.get("/{broadcast_id}")
async def get_broadcast(broadcast_id: str, _: dict = Depends(current_user), svc=Depends(get_broadcasts)):
    return public(await svc.get_doc(broadcast_id))


@router.post("/{broadcast_id}/run")
async def run_again(
    broadcast_id: str,
    request: Request,
    user: dict = Depends(require_role("broadcaster")),
    svc=Depends(get_broadcasts),
):
    doc = await svc.retry(broadcast_id, user)
    await audit(get_db(), str(user["_id"]), "broadcast.run_requested", broadcast_id, ip=client_ip(request))
    return public(doc)


@router.delete("/{broadcast_id}", status_code=204)
async def delete_broadcast(
    broadcast_id: str,
    request: Request,
    user: dict = Depends(require_role("broadcaster")),
    svc=Depends(get_broadcasts),
):
    doc = await svc.get_doc(broadcast_id)
    if doc["senderId"] != str(user["_id"]) and ROLE_RANK[user["role"]] < ROLE_RANK["admin"]:
        raise HTTPException(status_code=403, detail="Only the sender or an admin can remove this broadcast")
    await svc.delete(broadcast_id)
    await audit(get_db(), str(user["_id"]), "broadcast.delete", broadcast_id, ip=client_ip(request))


@router.post("/{broadcast_id}/cancel")
async def cancel_broadcast(
    broadcast_id: str,
    request: Request,
    user: dict = Depends(require_role("broadcaster")),
    svc=Depends(get_broadcasts),
):
    doc = await svc.get_doc(broadcast_id)
    if doc["senderId"] != str(user["_id"]) and ROLE_RANK[user["role"]] < ROLE_RANK["admin"]:
        raise HTTPException(status_code=403, detail="Only the sender or an admin can cancel this broadcast")
    updated = await svc.cancel(broadcast_id, user)
    await audit(get_db(), str(user["_id"]), "broadcast.cancel_requested", broadcast_id, ip=client_ip(request))
    return public(updated)
