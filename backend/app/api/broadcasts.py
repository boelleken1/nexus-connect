import re
<<<<<<< HEAD
from datetime import datetime, timezone
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from app.database import get_db
<<<<<<< HEAD
from app.dependencies import client_ip, get_agents, get_broadcasts
=======
from app.dependencies import client_ip, get_broadcasts
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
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


<<<<<<< HEAD
@router.get("/stats")
async def broadcast_stats(since: datetime, _: dict = Depends(current_user)):
    if since.tzinfo is None:
        since = since.replace(tzinfo=timezone.utc)
    return {"since": since.isoformat(), "count": await get_db().broadcasts.count_documents({"createdAt": {"$gte": since}})}


=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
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
<<<<<<< HEAD
    user: dict = Depends(require_role("user")),
=======
    user: dict = Depends(require_role("broadcaster")),
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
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
<<<<<<< HEAD
    user: dict = Depends(require_role("user")),
=======
    user: dict = Depends(require_role("broadcaster")),
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    svc=Depends(get_broadcasts),
):
    doc = await svc.retry(broadcast_id, user)
    await audit(get_db(), str(user["_id"]), "broadcast.run_requested", broadcast_id, ip=client_ip(request))
    return public(doc)


@router.delete("/{broadcast_id}", status_code=204)
async def delete_broadcast(
    broadcast_id: str,
    request: Request,
<<<<<<< HEAD
    user: dict = Depends(require_role("user")),
    svc=Depends(get_broadcasts),
):
    doc = await svc.get_doc(broadcast_id)
    if doc["senderId"] != str(user["_id"]) and ROLE_RANK[user["role"]] < ROLE_RANK["owner"]:
=======
    user: dict = Depends(require_role("broadcaster")),
    svc=Depends(get_broadcasts),
):
    doc = await svc.get_doc(broadcast_id)
    if doc["senderId"] != str(user["_id"]) and ROLE_RANK[user["role"]] < ROLE_RANK["admin"]:
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
        raise HTTPException(status_code=403, detail="Only the sender or an admin can remove this broadcast")
    await svc.delete(broadcast_id)
    await audit(get_db(), str(user["_id"]), "broadcast.delete", broadcast_id, ip=client_ip(request))


<<<<<<< HEAD
@router.post("/{broadcast_id}/confirm")
async def confirm_broadcast(
    broadcast_id: str,
    request: Request,
    user: dict = Depends(require_role("user")),
    svc=Depends(get_broadcasts),
    agents=Depends(get_agents),
):
    doc = await svc.get_doc(broadcast_id)
    if doc["senderId"] != str(user["_id"]) and ROLE_RANK[user["role"]] < ROLE_RANK["owner"]:
        raise HTTPException(status_code=403, detail="Only the sender or an admin can confirm this broadcast")
    job_id = doc.get("agentJobId")
    job = await get_db().agentJobs.find_one({"_id": job_id}) if job_id else None
    if not job:
        raise HTTPException(status_code=409, detail="This broadcast has no command waiting for you")
    await agents.confirm(job_id, {"_id": job["userId"]}, job["agentId"])
    await audit(get_db(), str(user["_id"]), "broadcast.confirmed_in_web", broadcast_id, ip=client_ip(request))
    return public(await svc.get_doc(broadcast_id))


=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
@router.post("/{broadcast_id}/cancel")
async def cancel_broadcast(
    broadcast_id: str,
    request: Request,
<<<<<<< HEAD
    user: dict = Depends(require_role("user")),
    svc=Depends(get_broadcasts),
):
    doc = await svc.get_doc(broadcast_id)
    if doc["senderId"] != str(user["_id"]) and ROLE_RANK[user["role"]] < ROLE_RANK["owner"]:
=======
    user: dict = Depends(require_role("broadcaster")),
    svc=Depends(get_broadcasts),
):
    doc = await svc.get_doc(broadcast_id)
    if doc["senderId"] != str(user["_id"]) and ROLE_RANK[user["role"]] < ROLE_RANK["admin"]:
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
        raise HTTPException(status_code=403, detail="Only the sender or an admin can cancel this broadcast")
    updated = await svc.cancel(broadcast_id, user)
    await audit(get_db(), str(user["_id"]), "broadcast.cancel_requested", broadcast_id, ip=client_ip(request))
    return public(updated)
