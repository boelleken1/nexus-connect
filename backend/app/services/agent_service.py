import logging
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from app.config import Settings
from app.services import app_config
from app.models.constants import AGENT_ACTIVE_STATUSES, ROLE_RANK
from app.utils.audit import audit
from app.utils.commands import render_command
from app.utils.mongo import safe_oid
from app.websocket.agent_manager import AgentHub
from app.websocket.manager import ConnectionManager

logger = logging.getLogger("nexus.agents")

ENQUEUEABLE = ["pending", "failed", "cancelled"]
COUNTDOWN_TOLERANCE = timedelta(seconds=1)


def now() -> datetime:
    return datetime.now(timezone.utc)


def aware(value: datetime | None) -> datetime | None:
    if value is not None and value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


def job_out(doc: dict) -> dict:
    keys = (
        "broadcastId", "message", "command", "status", "attempt",
        "countdownSeconds", "createdAt", "expiresAt", "activeDeadline", "countdownEndsAt",
<<<<<<< HEAD
        "confirmDeadline", "detail", "agentId", "hostname", "auto",
=======
        "confirmDeadline", "detail", "agentId", "hostname",
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    )
    out = {k: doc.get(k) for k in keys}
    out["id"] = doc["_id"]
    for key, value in out.items():
        if isinstance(value, datetime):
            out[key] = aware(value)
    return out


class AgentService:
    def __init__(self, db, hub: ConnectionManager, agent_hub: AgentHub, settings: Settings) -> None:
        self.db = db
        self.hub = hub
        self.agent_hub = agent_hub
        self.settings = settings
        self.broadcasts = None

    def attach(self, broadcasts) -> None:
        self.broadcasts = broadcasts

    async def register(self, user: dict, agent_id: str, hostname: str, version: str) -> None:
        stamp = now()
        await self.db.agents.update_one(
            {"_id": agent_id},
            {
                "$set": {"userId": str(user["_id"]), "hostname": hostname, "version": version, "lastSeen": stamp},
                "$setOnInsert": {"firstSeen": stamp, "connected": False},
            },
            upsert=True,
        )

    async def set_connected(self, user_id: str, agent_id: str, connected: bool) -> None:
        await self.db.agents.update_one(
            {"_id": agent_id, "userId": user_id}, {"$set": {"connected": connected, "lastSeen": now()}}
        )
        await self.hub.send_to_user(user_id, {"type": "agent.presence", "data": await self.status_for(user_id)})

    async def touch(self, user_id: str, agent_id: str) -> None:
        await self.db.agents.update_one({"_id": agent_id, "userId": user_id}, {"$set": {"lastSeen": now()}})

    async def is_online(self, user_id: str) -> bool:
        return bool(self.agent_hub.users_online(user_id))

    async def status_for(self, user_id: str) -> dict:
        rows = await self.db.agents.find({"userId": user_id}).sort("lastSeen", -1).to_list(20)
        agents = [
            {
                "id": r["_id"][:8],
                "hostname": r.get("hostname"),
                "version": r.get("version"),
                "lastSeen": aware(r.get("lastSeen")),
                "connected": self.agent_hub.is_live(user_id, r["_id"]),
            }
            for r in rows
        ]
        return {"connected": any(a["connected"] for a in agents), "agents": agents}

    async def get_job(self, job_id: str, user: dict) -> dict:
        doc = await self.db.agentJobs.find_one({"_id": job_id, "userId": str(user["_id"])})
        if not doc:
            raise HTTPException(status_code=404, detail="Job not found")
        return doc

    async def list_active(self, user: dict) -> list[dict]:
        return await self.db.agentJobs.find(
            {"userId": str(user["_id"]), "status": {"$in": list(AGENT_ACTIVE_STATUSES)}}
        ).sort("createdAt", 1).to_list(50)

    async def enqueue(self, broadcast: dict, template: str) -> dict | None:
        bid = broadcast["_id"]
        try:
            command = render_command(template, broadcast["message"])
        except ValueError as exc:
            await self.broadcasts.set_status(bid, "failed", str(exc))
            return None
        current = int(broadcast.get("agentAttempt") or 0)
        attempt = current + 1
        attempt_filter = (
            {"agentAttempt": current}
            if current
            else {"$or": [{"agentAttempt": {"$exists": False}}, {"agentAttempt": 0}]}
        )
        created = now()
        job_id = f"{bid}:{attempt}"
        moved = await self.db.broadcasts.find_one_and_update(
            {"_id": bid, "status": {"$in": ENQUEUEABLE}, "agentJobActive": {"$ne": True}, **attempt_filter},
            {
                "$set": {
                    "status": "pending",
                    "statusDetail": "Waiting for your desktop agent to pick this up.",
                    "updatedAt": created,
                    "sentAt": None,
                    "agentJobActive": True,
                    "agentJobId": job_id,
                    "agentAttempt": attempt,
                    "deliveryMode": None,
                }
            },
            return_document=ReturnDocument.AFTER,
        )
        if moved is None:
            return None
        job = {
            "_id": job_id,
            "broadcastId": str(bid),
            "attempt": attempt,
            "userId": broadcast["senderId"],
            "message": broadcast["message"],
            "command": command,
            "countdownSeconds": self.settings.agent_countdown_seconds,
<<<<<<< HEAD
            "auto": bool(broadcast.get("auto")),
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
            "status": "queued",
            "createdAt": created,
            "expiresAt": created + timedelta(seconds=self.settings.agent_job_ttl_seconds),
            "agentId": None,
            "hostname": None,
            "detail": None,
            "history": [{"at": created, "status": "queued"}],
        }
        try:
            await self.db.agentJobs.insert_one(job)
        except DuplicateKeyError:
            return None
        except Exception:
            logger.exception("Could not create agent job %s", job_id)
            await self.db.broadcasts.update_one({"_id": bid}, {"$set": {"agentJobActive": False}})
            await self.broadcasts.set_status(bid, "failed", "Could not queue the job for the desktop agent.")
            return None
        await self.broadcasts.emit("broadcast.updated", moved)
        await audit(self.db, broadcast["senderId"], "agent.job.queued", job_id)
        await self.agent_hub.send_to_user(broadcast["senderId"], {"type": "job.available", "data": job_out(job)})
        return job

    async def _context_ok(self, job: dict, user: dict) -> tuple[bool, str]:
<<<<<<< HEAD
        if ROLE_RANK[user["role"]] < ROLE_RANK["user"]:
=======
        if ROLE_RANK[user["role"]] < ROLE_RANK["broadcaster"]:
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
            return False, "Your role no longer allows sending broadcasts."
        template = await app_config.get_command(self.db)
        try:
            command = render_command(template, job["message"])
        except ValueError:
            return False, "The command setting is no longer valid."
        if command != job["command"]:
            return False, "The command setting changed after this job was queued."
        return True, ""

    async def _finish(self, job: dict, status: str, detail: str, broadcast_status: str, extra: dict | None = None) -> dict | None:
        stamp = now()
        updated = await self.db.agentJobs.find_one_and_update(
            {"_id": job["_id"], "status": {"$in": list(AGENT_ACTIVE_STATUSES)}},
            {
                "$set": {"status": status, "detail": detail, "completedAt": stamp},
                "$push": {"history": {"at": stamp, "status": status, "detail": detail}},
            },
            return_document=ReturnDocument.AFTER,
        )
        if updated is None:
            return None
        fields = {"agentJobActive": False, **(extra or {})}
        await self.broadcasts.set_status(safe_oid(updated["broadcastId"]), broadcast_status, detail, fields)
        await audit(self.db, updated["userId"], f"agent.job.{status}", updated["_id"], {"detail": detail[:200]})
        await self.agent_hub.send_to_user(updated["userId"], {"type": f"job.{status}", "data": job_out(updated)})
        return updated

    async def _advance(self, job: dict, expected: list[str], status: str, fields: dict, detail: str, broadcast_status: str, broadcast_detail: str) -> dict | None:
        stamp = now()
        updated = await self.db.agentJobs.find_one_and_update(
            {"_id": job["_id"], "status": {"$in": expected}},
            {
                "$set": {"status": status, "detail": detail, **fields},
                "$push": {"history": {"at": stamp, "status": status, "detail": detail}},
            },
            return_document=ReturnDocument.AFTER,
        )
        if updated is None:
            return None
        await self.broadcasts.set_status(safe_oid(updated["broadcastId"]), broadcast_status, broadcast_detail)
        await audit(self.db, updated["userId"], f"agent.job.{status}", updated["_id"])
        return updated

    @staticmethod
    def _conflict(job: dict) -> HTTPException:
        return HTTPException(status_code=409, detail=f"Job is {job['status']}")

    @staticmethod
    def _owned(job: dict, agent_id: str) -> None:
        if job.get("agentId") != agent_id:
            raise HTTPException(status_code=409, detail="Job belongs to a different agent")

    async def claim(self, job_id: str, user: dict, agent_id: str, hostname: str) -> dict:
        job = await self.get_job(job_id, user)
        if job["status"] == "claimed" and job.get("agentId") == agent_id:
            return job
        if job["status"] != "queued":
            raise self._conflict(job)
        if aware(job["expiresAt"]) < now():
            await self._finish(job, "failed", "Expired before a desktop agent picked it up.", "failed")
            raise HTTPException(status_code=409, detail="Job expired")
        ok, why = await self._context_ok(job, user)
        if not ok:
            await self._finish(job, "failed", why, "failed")
            raise HTTPException(status_code=403, detail=why)
        stamp = now()
        deadline = stamp + timedelta(seconds=job["countdownSeconds"] + self.settings.agent_prepare_grace_seconds)
        updated = await self._advance(
            job, ["queued"], "claimed",
            {"agentId": agent_id, "hostname": hostname, "claimedAt": stamp, "activeDeadline": deadline},
            f"Claimed by {hostname}",
            "pending", f"Picked up by desktop agent on {hostname}.",
        )
        if updated is None:
            current = await self.get_job(job_id, user)
            if current["status"] == "claimed" and current.get("agentId") == agent_id:
                return current
            raise self._conflict(current)
        return updated

    async def start_countdown(self, job_id: str, user: dict, agent_id: str) -> dict:
        job = await self.get_job(job_id, user)
        self._owned(job, agent_id)
        if job["status"] == "countdown":
            return job
        if job["status"] != "claimed":
            raise self._conflict(job)
        stamp = now()
        ends = stamp + timedelta(seconds=job["countdownSeconds"])
        updated = await self._advance(
            job, ["claimed"], "countdown",
            {"countdownStartedAt": stamp, "countdownEndsAt": ends},
            "Countdown started",
            "countdown", f"Countdown running on {job.get('hostname')}. You can still cancel it.",
        )
        if updated is None:
            raise self._conflict(await self.get_job(job_id, user))
        return updated

    async def prepare(self, job_id: str, user: dict, agent_id: str) -> dict:
        job = await self.get_job(job_id, user)
        self._owned(job, agent_id)
        if job["status"] == "preparing":
            return job
        if job["status"] != "countdown":
            raise self._conflict(job)
        if now() + COUNTDOWN_TOLERANCE < aware(job["countdownEndsAt"]):
            raise HTTPException(status_code=409, detail="The countdown has not finished")
        if now() > aware(job["activeDeadline"]):
            await self._finish(job, "failed", "The agent took too long to prepare this broadcast.", "failed")
            raise HTTPException(status_code=409, detail="Job expired")
        ok, why = await self._context_ok(job, user)
        if not ok:
            await self._finish(job, "failed", why, "failed")
            raise HTTPException(status_code=403, detail=why)
        updated = await self._advance(
            job, ["countdown"], "preparing", {}, "Preparing command",
            "countdown", "Countdown finished. Preparing the command.",
        )
        if updated is None:
            raise self._conflict(await self.get_job(job_id, user))
        return updated

    async def prepared(self, job_id: str, user: dict, agent_id: str, report) -> dict:
        job = await self.get_job(job_id, user)
        self._owned(job, agent_id)
        if job["status"] == "prepared":
            return job
        if job["status"] != "preparing":
            raise self._conflict(job)
        stamp = now()
        if report.pasted:
            note = "Command copied and a paste keystroke was sent to the game window (not verified). It has NOT been run. Waiting for you to check it and run it in game."
        elif report.focused:
            note = "Command copied to the clipboard and the game window focused. It has NOT been run. Waiting for you to paste and run it."
        else:
            note = "Command copied to the clipboard only; the game window could not be focused. It has NOT been run. Waiting for you."
        updated = await self._advance(
            job, ["preparing"], "prepared",
            {
                "preparedAt": stamp,
                "confirmDeadline": stamp + timedelta(seconds=self.settings.agent_confirm_timeout_seconds),
                "result": report.model_dump(),
            },
            note, "prepared", note,
        )
        if updated is None:
            raise self._conflict(await self.get_job(job_id, user))
        return updated

    async def confirm(self, job_id: str, user: dict, agent_id: str) -> dict:
        job = await self.get_job(job_id, user)
        self._owned(job, agent_id)
        if job["status"] == "confirmed":
            return job
        if job["status"] != "prepared":
            raise self._conflict(job)
        if now() > aware(job["confirmDeadline"]):
            raise HTTPException(status_code=409, detail="The confirmation window has expired")
<<<<<<< HEAD
        auto = bool(job.get("auto"))
        detail = (
            "Sent automatically by a repeat schedule: the agent pasted the command and pressed Enter. This is not verified by Emergency Hamburg."
            if auto
            else "The operator confirmed the command was run in game. This is not verified by Emergency Hamburg."
        )
        updated = await self._finish(
            job, "confirmed", detail, "sent",
            {"sentAt": now(), "deliveryMode": "agent-auto" if auto else "agent-operator", "deliveryReference": job["_id"]},
=======
        detail = "The operator confirmed the command was run in game. This is not verified by Emergency Hamburg."
        updated = await self._finish(
            job, "confirmed", detail, "sent",
            {"sentAt": now(), "deliveryMode": "agent-operator", "deliveryReference": job["_id"]},
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
        )
        if updated is None:
            raise self._conflict(await self.get_job(job_id, user))
        return updated

    async def fail(self, job_id: str, user: dict, agent_id: str, code: str, detail: str) -> dict:
        job = await self.get_job(job_id, user)
        self._owned(job, agent_id)
        if job["status"] == "failed":
            return job
        text = detail or code.replace("_", " ").capitalize()
        updated = await self._finish(job, "failed", f"Desktop agent: {text}", "failed")
        if updated is None:
            raise self._conflict(await self.get_job(job_id, user))
        return updated

    async def cancel_by_agent(self, job_id: str, user: dict, agent_id: str, reason: str) -> dict:
        job = await self.get_job(job_id, user)
        self._owned(job, agent_id)
        if job["status"] == "cancelled":
            return job
        names = {"operator": "the operator", "shutdown": "agent shutdown", "game_closed": "the game window closing", "other": "the agent"}
        updated = await self._finish(job, "cancelled", f"Cancelled by {names[reason]}.", "cancelled")
        if updated is None:
            raise self._conflict(await self.get_job(job_id, user))
        return updated

    async def cancel_for_broadcast(self, broadcast: dict, actor: dict) -> dict | None:
        job_id = broadcast.get("agentJobId")
        if not job_id:
            return None
        job = await self.db.agentJobs.find_one({"_id": job_id})
        if not job:
            return None
        return await self._finish(job, "cancelled", f"Cancelled by {actor['username']} from the web app.", "cancelled")

    async def janitor(self) -> None:
        stamp = now()
        for job in await self.db.agentJobs.find({"status": "queued", "expiresAt": {"$lt": stamp}}).to_list(50):
            await self._finish(job, "failed", "Expired before a desktop agent picked it up.", "failed")
        stuck = await self.db.agentJobs.find(
            {"status": {"$in": ["claimed", "countdown", "preparing"]}, "activeDeadline": {"$lt": stamp}}
        ).to_list(50)
        for job in stuck:
            await self._finish(job, "failed", "The desktop agent did not finish preparing this broadcast in time. Nothing was run.", "failed")
        for job in await self.db.agentJobs.find({"status": "prepared", "confirmDeadline": {"$lt": stamp}}).to_list(50):
            await self._finish(
                job, "failed",
                "Not confirmed by the operator in time. Whether the command was run is unknown; check in game before retrying.",
                "failed",
            )
