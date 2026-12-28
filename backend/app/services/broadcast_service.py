import logging
from datetime import datetime, timezone

from fastapi import HTTPException
from pymongo import ReturnDocument

from app.services import app_config
from app.services.agent_service import AgentService
from app.utils.audit import audit
from app.utils.mongo import public, to_oid
from app.websocket.manager import ConnectionManager

logger = logging.getLogger("nexus.broadcasts")

NO_AGENT_DETAIL = "No desktop agent is connected for your account. Start the Nexus Connect desktop agent and try again."
RESENDABLE = ("failed", "cancelled")


def now() -> datetime:
    return datetime.now(timezone.utc)


class BroadcastService:
    def __init__(self, db, hub: ConnectionManager, agents: AgentService) -> None:
        self.db = db
        self.hub = hub
        self.agents = agents

    async def emit(self, kind: str, doc: dict) -> None:
        await self.hub.send_to_all({"type": kind, "data": public(doc)})

    async def get_doc(self, broadcast_id: str) -> dict:
        doc = await self.db.broadcasts.find_one({"_id": to_oid(broadcast_id)})
        if not doc:
            raise HTTPException(status_code=404, detail="Broadcast not found")
        return doc

<<<<<<< HEAD
    async def create(self, user: dict, message: str, auto: bool = False) -> dict:
=======
    async def create(self, user: dict, message: str) -> dict:
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
        if not await self.agents.is_online(str(user["_id"])):
            raise HTTPException(status_code=409, detail=NO_AGENT_DETAIL)
        created = now()
        doc = {
            "senderId": str(user["_id"]),
            "senderName": user["username"],
            "message": message,
            "status": "pending",
            "statusDetail": "Waiting for your desktop agent to pick this up.",
            "createdAt": created,
            "updatedAt": created,
            "sentAt": None,
            "deliveryMode": None,
            "deliveryReference": None,
            "agentJobActive": False,
<<<<<<< HEAD
            "auto": auto,
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
        }
        res = await self.db.broadcasts.insert_one(doc)
        doc["_id"] = res.inserted_id
        await self.emit("broadcast.created", doc)
        template = await app_config.get_command(self.db)
        await self.agents.enqueue(doc, template)
        return await self.get_doc(str(res.inserted_id))

    async def set_status(self, oid, status: str, detail: str, extra: dict | None = None) -> dict | None:
        fields = {"status": status, "statusDetail": detail, "updatedAt": now(), **(extra or {})}
        doc = await self.db.broadcasts.find_one_and_update(
            {"_id": oid}, {"$set": fields}, return_document=ReturnDocument.AFTER
        )
        if doc:
            await self.emit("broadcast.updated", doc)
        return doc

    async def retry(self, broadcast_id: str, actor: dict) -> dict:
        doc = await self.get_doc(broadcast_id)
        if doc["status"] not in RESENDABLE:
            raise HTTPException(status_code=409, detail=f"Cannot run a broadcast that is {doc['status']}")
        if str(actor["_id"]) != doc["senderId"]:
            raise HTTPException(status_code=403, detail="Only the sender can run this through their desktop agent")
        if doc.get("agentJobActive"):
            raise HTTPException(status_code=409, detail="A desktop agent job is already active for this broadcast")
        if not await self.agents.is_online(doc["senderId"]):
            raise HTTPException(status_code=409, detail=NO_AGENT_DETAIL)
        await self.agents.enqueue(doc, await app_config.get_command(self.db))
        return await self.get_doc(broadcast_id)

    async def delete(self, broadcast_id: str) -> dict:
        doc = await self.get_doc(broadcast_id)
        if doc["status"] not in ("pending", "cancelled", "failed", "sent") or doc.get("agentJobActive"):
            raise HTTPException(status_code=409, detail="A broadcast with an active agent job cannot be removed")
        res = await self.db.broadcasts.delete_one({"_id": doc["_id"], "agentJobActive": {"$ne": True}})
        if res.deleted_count:
            await self.hub.send_to_all({"type": "broadcast.deleted", "data": {"id": broadcast_id}})
        return doc

    async def cancel(self, broadcast_id: str, actor: dict) -> dict:
        doc = await self.get_doc(broadcast_id)
        if doc.get("agentJobActive"):
            await self.agents.cancel_for_broadcast(doc, actor)
            return await self.get_doc(broadcast_id)
        updated = await self.db.broadcasts.find_one_and_update(
            {"_id": doc["_id"], "status": "pending", "agentJobActive": {"$ne": True}},
            {"$set": {"status": "cancelled", "statusDetail": f"Cancelled by {actor['username']}.", "updatedAt": now()}},
            return_document=ReturnDocument.AFTER,
        )
        if updated is None:
            raise HTTPException(status_code=409, detail=f"A {doc['status']} broadcast cannot be cancelled")
        await self.emit("broadcast.updated", updated)
        await audit(self.db, str(actor["_id"]), "broadcast.cancelled", broadcast_id)
        return updated

    async def recover_interrupted(self) -> None:
        stale = await self.db.agentJobs.update_many(
            {"status": {"$in": ["queued", "claimed", "countdown", "preparing"]}},
            {"$set": {"status": "failed", "detail": "Backend restarted before this job finished. Nothing was run.", "completedAt": now()}},
        )
        if stale.modified_count:
            await self.db.broadcasts.update_many(
                {"agentJobActive": True, "status": {"$in": ["pending", "countdown"]}},
                {"$set": {"status": "failed", "statusDetail": "Backend restarted before the desktop agent finished. Nothing was run.", "agentJobActive": False, "updatedAt": now()}},
            )
