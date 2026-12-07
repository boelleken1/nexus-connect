import logging
from datetime import datetime, timezone

from fastapi import HTTPException
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from app.middleware.auth import accessible_server_ids
from app.services.eh_service import (
    ConnectionFailed,
    ConnectionStatus,
    EHProvider,
    IntegrationUnavailable,
    ServerOffline,
)
from app.utils.mongo import public, safe_oid, to_oid
from app.websocket.manager import ConnectionManager

logger = logging.getLogger("nexus.servers")

AGENT_DETAIL = "Delivered through a desktop agent. Server status is not monitored."


def now() -> datetime:
    return datetime.now(timezone.utc)


class ServerService:
    def __init__(self, db, eh: EHProvider, hub: ConnectionManager) -> None:
        self.db = db
        self.eh = eh
        self.hub = hub

    @staticmethod
    def ref(server: dict) -> str:
        return server.get("ehRef") or str(server["_id"])

    async def list_for(self, user: dict) -> list[dict]:
        ids = accessible_server_ids(user)
        query: dict = {}
        if ids is not None:
            query = {"_id": {"$in": [o for o in map(safe_oid, ids) if o]}}
        return await self.db.servers.find(query).sort("name", 1).to_list(500)

    async def get_doc(self, server_id: str) -> dict:
        doc = await self.db.servers.find_one({"_id": to_oid(server_id)})
        if not doc:
            raise HTTPException(status_code=404, detail="Server not found")
        return doc

    async def create(self, data, actor: dict) -> dict:
        doc = {
            "name": data.name,
            "maxPlayers": data.maxPlayers,
            "online": False,
            "playerCount": 0,
            "lastSeen": None,
            "lastChecked": None,
            "connectionState": "disconnected",
            "connectionDetail": None,
            "autoConnect": False,
            "delivery": data.delivery,
            "createdAt": now(),
            "createdBy": str(actor["_id"]),
        }
        if data.ehRef:
            doc["ehRef"] = data.ehRef
        if data.commandTemplate:
            doc["commandTemplate"] = data.commandTemplate
        if data.delivery == "agent":
            doc["connectionState"] = "agent"
            doc["connectionDetail"] = AGENT_DETAIL
        try:
            res = await self.db.servers.insert_one(doc)
        except DuplicateKeyError:
            raise HTTPException(status_code=409, detail="A server with this EH reference already exists")
        doc["_id"] = res.inserted_id
        await self.emit(doc)
        return doc

    async def update(self, server_id: str, data) -> dict:
        changes = data.model_dump(exclude_unset=True)
        if not changes:
            return await self.get_doc(server_id)
        unset = {}
        existing = await self.get_doc(server_id)
        delivery = changes.get("delivery", existing.get("delivery", "integration"))
        template = changes["commandTemplate"] if "commandTemplate" in changes else existing.get("commandTemplate")
        if delivery == "agent" and not template:
            raise HTTPException(status_code=422, detail="Desktop agent delivery requires a command template")
        if "ehRef" in changes and not changes["ehRef"]:
            changes.pop("ehRef")
            unset["ehRef"] = ""
        if "commandTemplate" in changes and not changes["commandTemplate"]:
            changes.pop("commandTemplate")
            unset["commandTemplate"] = ""
        if delivery == "agent" and existing.get("delivery") != "agent":
            changes["connectionState"] = "agent"
            changes["connectionDetail"] = AGENT_DETAIL
            changes["online"] = False
            changes["playerCount"] = 0
            changes["autoConnect"] = False
        update: dict = {}
        if changes:
            update["$set"] = changes
        if unset:
            update["$unset"] = unset
        try:
            doc = await self.db.servers.find_one_and_update(
                {"_id": to_oid(server_id)}, update, return_document=ReturnDocument.AFTER
            )
        except DuplicateKeyError:
            raise HTTPException(status_code=409, detail="A server with this EH reference already exists")
        if not doc:
            raise HTTPException(status_code=404, detail="Server not found")
        await self.emit(doc)
        return doc

    async def delete(self, server_id: str) -> None:
        server = await self.get_doc(server_id)
        try:
            await self.eh.service.disconnect(self.ref(server))
        except Exception:
            logger.info("Disconnect during delete skipped for %s", server_id)
        await self.db.broadcasts.update_many(
            {"serverId": server_id, "status": {"$in": ["pending", "draft", "sending", "countdown", "prepared"]}},
            {"$set": {"status": "failed", "statusDetail": "Server was removed before delivery", "updatedAt": now(), "agentJobActive": False}},
        )
        await self.db.agentJobs.update_many(
            {"serverId": server_id, "status": {"$in": ["queued", "claimed", "countdown", "preparing", "prepared"]}},
            {"$set": {"status": "failed", "detail": "Server was removed", "completedAt": now()}},
        )
        await self.db.servers.delete_one({"_id": server["_id"]})
        await self.hub.send_to_server(server_id, {"type": "server.deleted", "data": {"id": server_id}})

    async def connect(self, server_id: str) -> dict:
        server = await self.get_doc(server_id)
        self._not_agent(server)
        try:
            await self.eh.service.connect(self.ref(server), max_players=server["maxPlayers"])
        except IntegrationUnavailable as exc:
            raise HTTPException(status_code=503, detail=str(exc))
        except ConnectionFailed as exc:
            raise HTTPException(status_code=502, detail=str(exc))
        await self.db.servers.update_one({"_id": server["_id"]}, {"$set": {"autoConnect": True}})
        await self.log_connection(server, "connect_requested")
        return await self.refresh(server_id)

    async def disconnect(self, server_id: str) -> dict:
        server = await self.get_doc(server_id)
        self._not_agent(server)
        try:
            await self.eh.service.disconnect(self.ref(server))
        except IntegrationUnavailable as exc:
            raise HTTPException(status_code=503, detail=str(exc))
        await self.db.servers.update_one({"_id": server["_id"]}, {"$set": {"autoConnect": False}})
        await self.log_connection(server, "disconnect_requested")
        return await self.refresh(server_id)

    async def log_connection(self, server: dict, event: str, detail: str | None = None) -> None:
        await self.db.connections.insert_one(
            {
                "serverId": str(server["_id"]),
                "serverName": server.get("name"),
                "event": event,
                "detail": detail,
                "at": now(),
            }
        )

    async def refresh(self, server_id: str) -> dict:
        server = await self.get_doc(server_id)
        updated = await self.poll_server(server)
        return updated or server

    @staticmethod
    def _not_agent(server: dict) -> None:
        if server.get("delivery") == "agent":
            raise HTTPException(
                status_code=409,
                detail="This server uses desktop agent delivery. There is no integration connection to manage.",
            )

    async def poll_server(self, server: dict) -> dict | None:
        if server.get("delivery") == "agent":
            return await self._poll_agent_server(server)
        svc = self.eh.service
        ref = self.ref(server)
        info = None
        try:
            status = await svc.get_connection_status(ref)
            if status.state == "disconnected" and server.get("autoConnect"):
                await self.log_connection(server, "reconnect_attempt")
                try:
                    await svc.connect(ref, max_players=server.get("maxPlayers"))
                    status = await svc.get_connection_status(ref)
                except (IntegrationUnavailable, ConnectionFailed) as exc:
                    await self.log_connection(server, "reconnect_failed", str(exc))
            if status.state == "connected":
                info = await svc.get_server_info(ref)
        except IntegrationUnavailable as exc:
            status = ConnectionStatus("unavailable", str(exc))
        except ServerOffline:
            status = ConnectionStatus("disconnected", "Server reported offline")
        except Exception:
            logger.exception("Status check failed for server %s", server["_id"])
            status = ConnectionStatus("error", "Status check failed")

        online = bool(info and info.online)
        fields = {
            "online": online,
            "playerCount": info.player_count if online else 0,
            "connectionState": status.state,
            "connectionDetail": status.detail,
        }
        if online and info.max_players:
            fields["maxPlayers"] = info.max_players
        changed = any(server.get(k) != v for k, v in fields.items())
        stamp = now()
        fields["lastChecked"] = stamp
        if online:
            fields["lastSeen"] = stamp

        if server.get("online") != online:
            await self.log_connection(server, "online" if online else "offline", status.detail)
        elif server.get("connectionState") != status.state:
            await self.log_connection(server, f"state_{status.state}", status.detail)

        updated = await self.db.servers.find_one_and_update(
            {"_id": server["_id"]}, {"$set": fields}, return_document=ReturnDocument.AFTER
        )
        if updated and (changed or online):
            await self.emit(updated)
        return updated

    async def _poll_agent_server(self, server: dict) -> dict | None:
        fields = {"online": False, "playerCount": 0, "connectionState": "agent", "connectionDetail": AGENT_DETAIL}
        changed = any(server.get(k) != v for k, v in fields.items())
        fields["lastChecked"] = now()
        updated = await self.db.servers.find_one_and_update(
            {"_id": server["_id"]}, {"$set": fields}, return_document=ReturnDocument.AFTER
        )
        if updated and changed:
            await self.emit(updated)
        return updated

    async def emit(self, server: dict) -> None:
        await self.hub.send_to_server(str(server["_id"]), {"type": "server.updated", "data": public(server)})
