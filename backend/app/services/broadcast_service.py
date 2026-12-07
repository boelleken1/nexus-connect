import logging
from datetime import datetime, timezone

from fastapi import HTTPException
from pymongo import ReturnDocument

from app.services.agent_service import AgentService
from app.services.eh_service import EHProvider, IntegrationUnavailable, ServerOffline
from app.services.server_service import ServerService
from app.utils.audit import audit
from app.utils.commands import validate_single_line
from app.utils.mongo import public, to_oid
from app.websocket.manager import ConnectionManager

logger = logging.getLogger("nexus.broadcasts")

OFFLINE_DETAIL = "Server is offline. Not delivered; it will be sent automatically when the server reconnects."
NO_AGENT_DETAIL = "No desktop agent is connected for your account. Start the Nexus Connect desktop agent and try again."
RESENDABLE = ("draft", "pending", "failed", "cancelled")


def now() -> datetime:
    return datetime.now(timezone.utc)


class BroadcastService:
    def __init__(
        self, db, eh: EHProvider, hub: ConnectionManager, servers: ServerService, agents: AgentService
    ) -> None:
        self.db = db
        self.eh = eh
        self.hub = hub
        self.servers = servers
        self.agents = agents

    async def emit(self, kind: str, doc: dict) -> None:
        await self.hub.send_to_server(doc["serverId"], {"type": kind, "data": public(doc)})

    async def get_doc(self, broadcast_id: str) -> dict:
        doc = await self.db.broadcasts.find_one({"_id": to_oid(broadcast_id)})
        if not doc:
            raise HTTPException(status_code=404, detail="Broadcast not found")
        return doc

    async def create(self, user: dict, data, is_test: bool = False) -> dict:
        server = await self.servers.get_doc(data.serverId)
        created = now()
        scheduled = data.scheduledFor
        future = bool(scheduled and scheduled > created)
        agent_delivery = server.get("delivery") == "agent"
        immediate = False
        if agent_delivery:
            try:
                validate_single_line(data.message)
            except ValueError as exc:
                raise HTTPException(status_code=422, detail=str(exc))
            if data.mode == "send" and not server.get("commandTemplate"):
                raise HTTPException(status_code=409, detail="This server has no command template configured.")
        if data.mode == "draft":
            status, detail = "draft", "Saved as draft. Not sent."
        elif future:
            status, detail = "pending", "Scheduled. Not sent yet."
        elif agent_delivery:
            if not await self.agents.is_online(str(user["_id"])):
                raise HTTPException(status_code=409, detail=NO_AGENT_DETAIL)
            status, detail, immediate = "pending", "Waiting for your desktop agent to pick this up.", True
        elif not server.get("online"):
            status, detail = "pending", OFFLINE_DETAIL
        else:
            status, detail, immediate = "pending", "Queued for delivery.", True
        doc = {
            "serverId": str(server["_id"]),
            "serverName": server["name"],
            "senderId": str(user["_id"]),
            "senderName": user["username"],
            "type": data.type,
            "message": data.message,
            "status": status,
            "statusDetail": detail,
            "createdAt": created,
            "updatedAt": created,
            "sentAt": None,
            "scheduledFor": scheduled,
            "deliveryMode": None,
            "deliveryReference": None,
            "isTest": is_test,
            "delivery": "agent" if agent_delivery else "integration",
            "agentJobActive": False,
        }
        res = await self.db.broadcasts.insert_one(doc)
        doc["_id"] = res.inserted_id
        await self.emit("broadcast.created", doc)
        if immediate:
            await self.dispatch(str(res.inserted_id))
        return await self.get_doc(str(res.inserted_id))

    async def set_status(self, oid, status: str, detail: str, extra: dict | None = None) -> dict | None:
        fields = {"status": status, "statusDetail": detail, "updatedAt": now(), **(extra or {})}
        doc = await self.db.broadcasts.find_one_and_update(
            {"_id": oid}, {"$set": fields}, return_document=ReturnDocument.AFTER
        )
        if doc:
            await self.emit("broadcast.updated", doc)
        return doc

    async def dispatch(self, broadcast_id: str) -> None:
        oid = to_oid(broadcast_id)
        doc = await self.db.broadcasts.find_one({"_id": oid})
        if not doc:
            return
        server = await self.db.servers.find_one({"_id": to_oid(doc["serverId"])})
        if server and server.get("delivery") == "agent":
            await self._dispatch_agent(doc, server)
            return
        claimed = await self.db.broadcasts.find_one_and_update(
            {"_id": oid, "status": {"$in": ["pending", "draft"]}},
            {"$set": {"status": "sending", "statusDetail": "Sending", "updatedAt": now()}},
            return_document=ReturnDocument.AFTER,
        )
        if not claimed:
            return
        await self.emit("broadcast.updated", claimed)
        server = await self.db.servers.find_one({"_id": to_oid(claimed["serverId"])})
        if not server or not server.get("online"):
            await self.set_status(oid, "pending", OFFLINE_DETAIL)
            return
        try:
            result = await self.eh.service.send_broadcast(
                self.servers.ref(server), claimed["type"], claimed["message"]
            )
        except ServerOffline:
            await self.set_status(oid, "pending", OFFLINE_DETAIL)
            return
        except IntegrationUnavailable as exc:
            await self.set_status(oid, "pending", str(exc))
            return
        except Exception:
            logger.exception("Delivery error for broadcast %s", broadcast_id)
            await self.set_status(oid, "failed", "Delivery error. The broadcast was not confirmed as delivered.")
            await audit(self.db, "system", "broadcast.failed", broadcast_id)
            return
        if result.confirmed:
            await self.set_status(
                oid,
                "sent",
                result.detail or "Delivery confirmed by the integration",
                {"sentAt": now(), "deliveryMode": self.eh.service.mode, "deliveryReference": result.reference},
            )
            await audit(self.db, "system", "broadcast.sent", broadcast_id, {"mode": self.eh.service.mode})
        else:
            await self.set_status(oid, "failed", result.detail or "Delivery was not confirmed by the integration")
            await audit(self.db, "system", "broadcast.failed", broadcast_id)

    async def _dispatch_agent(self, doc: dict, server: dict) -> None:
        if doc["status"] not in RESENDABLE or doc.get("agentJobActive"):
            return
        if not await self.agents.is_online(doc["senderId"]):
            if doc["status"] == "pending":
                await self.set_status(doc["_id"], "failed", "No desktop agent was connected when this broadcast was due. Nothing was run.")
            return
        await self.agents.enqueue(doc, server)

    async def send_now(self, broadcast_id: str, actor: dict | None = None) -> dict:
        doc = await self.get_doc(broadcast_id)
        if doc["status"] not in RESENDABLE:
            raise HTTPException(status_code=409, detail=f"Cannot send a broadcast that is {doc['status']}")
        oid = doc["_id"]
        server = await self.db.servers.find_one({"_id": to_oid(doc["serverId"])})
        if server and server.get("delivery") == "agent":
            if actor is not None and str(actor["_id"]) != doc["senderId"]:
                raise HTTPException(status_code=403, detail="Only the sender can deliver this through their desktop agent")
            if doc.get("agentJobActive"):
                raise HTTPException(status_code=409, detail="A desktop agent job is already active for this broadcast")
            if not await self.agents.is_online(doc["senderId"]):
                raise HTTPException(status_code=409, detail=NO_AGENT_DETAIL)
            await self.db.broadcasts.update_one({"_id": oid}, {"$set": {"scheduledFor": None}})
            await self.dispatch(broadcast_id)
            return await self.get_doc(broadcast_id)
        await self.db.broadcasts.update_one(
            {"_id": oid, "status": {"$in": ["draft", "failed", "cancelled"]}}, {"$set": {"status": "pending"}}
        )
        await self.db.broadcasts.update_one({"_id": oid}, {"$set": {"scheduledFor": None}})
        if not server or not server.get("online"):
            await self.set_status(oid, "pending", OFFLINE_DETAIL)
        else:
            await self.dispatch(broadcast_id)
        return await self.get_doc(broadcast_id)

    async def delete(self, broadcast_id: str) -> dict:
        doc = await self.get_doc(broadcast_id)
        if doc["status"] not in ("draft", "pending", "cancelled") or doc.get("agentJobActive"):
            raise HTTPException(status_code=409, detail="Only draft, pending or cancelled broadcasts without an active agent job can be removed")
        res = await self.db.broadcasts.delete_one(
            {"_id": doc["_id"], "status": {"$in": ["draft", "pending", "cancelled"]}, "agentJobActive": {"$ne": True}}
        )
        if res.deleted_count:
            await self.hub.send_to_server(doc["serverId"], {"type": "broadcast.deleted", "data": {"id": broadcast_id}})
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

    async def dispatch_due(self, server_id: str) -> None:
        due = (
            await self.db.broadcasts.find(
                {
                    "serverId": server_id,
                    "status": "pending",
                    "agentJobActive": {"$ne": True},
                    "$or": [{"scheduledFor": None}, {"scheduledFor": {"$lte": now()}}],
                },
                {"_id": 1},
            )
            .sort("createdAt", 1)
            .to_list(20)
        )
        for item in due:
            await self.dispatch(str(item["_id"]))

    async def recover_interrupted(self) -> None:
        res = await self.db.broadcasts.update_many(
            {"status": "sending"},
            {
                "$set": {
                    "status": "failed",
                    "statusDetail": "Interrupted before delivery was confirmed. Delivery state is unknown; check in game before resending.",
                    "updatedAt": now(),
                }
            },
        )
        if res.modified_count:
            logger.warning("Marked %d interrupted broadcasts as failed", res.modified_count)
        stale = await self.db.agentJobs.update_many(
            {"status": {"$in": ["queued", "claimed", "countdown", "preparing"]}},
            {"$set": {"status": "failed", "detail": "Backend restarted before this job finished. Nothing was run.", "completedAt": now()}},
        )
        if stale.modified_count:
            await self.db.broadcasts.update_many(
                {"agentJobActive": True, "status": {"$in": ["pending", "countdown"]}},
                {"$set": {"status": "failed", "statusDetail": "Backend restarted before the desktop agent finished. Nothing was run.", "agentJobActive": False, "updatedAt": now()}},
            )
