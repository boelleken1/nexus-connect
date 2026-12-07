import re
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from app.database import get_db
from app.dependencies import client_ip, get_broadcasts
from app.middleware.auth import accessible_server_ids, can_access, current_user, require_role
from app.models.constants import ROLE_RANK
from app.schemas.schemas import BroadcastCreate
from app.utils.audit import audit
from app.utils.mongo import public

router = APIRouter(prefix="/api/broadcasts", tags=["broadcasts"])

Status = Literal["draft", "pending", "countdown", "prepared", "sending", "sent", "failed", "cancelled"]


def build_query(
    user: dict,
    server_id: str | None = None,
    status: str | None = None,
    sender_id: str | None = None,
    search: str | None = None,
) -> dict:
    query: dict = {}
    ids = accessible_server_ids(user)
    if server_id:
        if not can_access(user, server_id):
            raise HTTPException(status_code=403, detail="No access to this server")
        query["serverId"] = server_id
    elif ids is not None:
        query["serverId"] = {"$in": ids}
    if status:
        query["status"] = status
    if sender_id:
        query["senderId"] = sender_id
    if search:
        query["message"] = {"$regex": re.escape(search[:100]), "$options": "i"}
    return query


async def load_accessible(broadcast_id: str, user: dict, svc) -> dict:
    doc = await svc.get_doc(broadcast_id)
    if not can_access(user, doc["serverId"]):
        raise HTTPException(status_code=404, detail="Broadcast not found")
    return doc


@router.get("")
async def list_broadcasts(
    serverId: str | None = Query(default=None, max_length=64),
    status: Status | None = None,
    limit: int = Query(default=50, ge=1, le=100),
    user: dict = Depends(current_user),
):
    query = build_query(user, serverId, status)
    docs = await get_db().broadcasts.find(query).sort("createdAt", -1).to_list(limit)
    return [public(d) for d in docs]


@router.post("", status_code=201)
async def create_broadcast(
    body: BroadcastCreate,
    request: Request,
    user: dict = Depends(require_role("broadcaster")),
    svc=Depends(get_broadcasts),
):
    if not can_access(user, body.serverId):
        raise HTTPException(status_code=403, detail="No access to this server")
    doc = await svc.create(user, body)
    await audit(get_db(), str(user["_id"]), "broadcast.create", str(doc["_id"]), {"serverId": body.serverId, "mode": body.mode}, client_ip(request))
    return public(doc)


@router.get("/{broadcast_id}")
async def get_broadcast(broadcast_id: str, user: dict = Depends(current_user), svc=Depends(get_broadcasts)):
    return public(await load_accessible(broadcast_id, user, svc))


@router.post("/{broadcast_id}/send")
async def send_broadcast(
    broadcast_id: str,
    request: Request,
    user: dict = Depends(require_role("broadcaster")),
    svc=Depends(get_broadcasts),
):
    await load_accessible(broadcast_id, user, svc)
    doc = await svc.send_now(broadcast_id, user)
    await audit(get_db(), str(user["_id"]), "broadcast.send_requested", broadcast_id, ip=client_ip(request))
    return public(doc)


@router.delete("/{broadcast_id}", status_code=204)
async def delete_broadcast(
    broadcast_id: str,
    request: Request,
    user: dict = Depends(require_role("broadcaster")),
    svc=Depends(get_broadcasts),
):
    doc = await load_accessible(broadcast_id, user, svc)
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
    doc = await load_accessible(broadcast_id, user, svc)
    if doc["senderId"] != str(user["_id"]) and ROLE_RANK[user["role"]] < ROLE_RANK["admin"]:
        raise HTTPException(status_code=403, detail="Only the sender or an admin can cancel this broadcast")
    updated = await svc.cancel(broadcast_id, user)
    await audit(get_db(), str(user["_id"]), "broadcast.cancel_requested", broadcast_id, ip=client_ip(request))
    return public(updated)
