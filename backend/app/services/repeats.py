import asyncio
import logging
from datetime import datetime, timedelta, timezone

from bson import ObjectId
from fastapi import HTTPException

logger = logging.getLogger("nexus.repeats")

BUSY = ("pending", "countdown", "prepared")


def now() -> datetime:
    return datetime.now(timezone.utc)


def aware(value: datetime | None) -> datetime | None:
    if value is not None and value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


def public_repeat(doc: dict | None) -> dict | None:
    if not doc:
        return None
    return {
        "id": str(doc["_id"]),
        "message": doc["message"],
        "intervalMinutes": doc["intervalMinutes"],
        "endsAt": aware(doc.get("endsAt")),
        "nextRunAt": aware(doc.get("nextRunAt")),
        "runs": doc.get("runs", 0),
        "active": doc.get("active", False),
        "note": doc.get("note"),
        "stoppedReason": doc.get("stoppedReason"),
    }


class RepeatService:
    def __init__(self, db, broadcasts, agents) -> None:
        self.db = db
        self.broadcasts = broadcasts
        self.agents = agents

    async def current(self, user_id: str) -> dict | None:
        doc = await self.db.repeats.find_one({"userId": user_id}, sort=[("createdAt", -1)])
        return public_repeat(doc)

    async def start(self, user: dict, message: str, interval_minutes: int, duration_minutes: int | None) -> dict:
        user_id = str(user["_id"])
        if await self.db.repeats.find_one({"userId": user_id, "active": True}):
            raise HTTPException(status_code=409, detail="A repeat is already running. Stop it first")
        if not await self.agents.is_online(user_id):
            raise HTTPException(status_code=409, detail="Your desktop agent is not connected, so nothing can repeat")
        stamp = now()
        doc = {
            "userId": user_id,
            "message": message,
            "intervalMinutes": interval_minutes,
            "endsAt": stamp + timedelta(minutes=duration_minutes) if duration_minutes else None,
            "nextRunAt": stamp,
            "runs": 0,
            "active": True,
            "note": None,
            "stoppedReason": None,
            "createdAt": stamp,
        }
        res = await self.db.repeats.insert_one(doc)
        doc["_id"] = res.inserted_id
        return public_repeat(doc)

    async def stop(self, user_id: str, reason: str = "Stopped by you") -> dict | None:
        doc = await self.db.repeats.find_one_and_update(
            {"userId": user_id, "active": True},
            {"$set": {"active": False, "stoppedReason": reason, "nextRunAt": None}},
            return_document=True,
        )
        return public_repeat(doc)

    async def tick(self) -> None:
        stamp = now()
        async for doc in self.db.repeats.find({"active": True}):
            ends = aware(doc.get("endsAt"))
            if ends and stamp >= ends:
                await self.db.repeats.update_one({"_id": doc["_id"]}, {"$set": {"active": False, "stoppedReason": "Finished", "nextRunAt": None}})
                continue
            if aware(doc["nextRunAt"]) > stamp:
                continue
            await self._run(doc, stamp)

    async def _run(self, doc: dict, stamp: datetime) -> None:
        user_id = doc["userId"]
        step = timedelta(minutes=doc["intervalMinutes"])
        if await self.db.broadcasts.find_one({"senderId": user_id, "status": {"$in": list(BUSY)}}):
            await self.db.repeats.update_one({"_id": doc["_id"]}, {"$set": {"nextRunAt": stamp + timedelta(seconds=15), "note": "Waiting for the previous broadcast to finish"}})
            return
        user = await self.db.users.find_one({"_id": ObjectId(user_id)})
        if not user:
            await self.stop(user_id, "The account no longer exists")
            return
        try:
            await self.broadcasts.create(user, doc["message"], auto=True)
        except HTTPException as exc:
            await self.db.repeats.update_one({"_id": doc["_id"]}, {"$set": {"nextRunAt": stamp + step, "note": f"Skipped this time: {exc.detail}"}})
            return
        await self.db.repeats.update_one(
            {"_id": doc["_id"]},
            {"$set": {"nextRunAt": stamp + step, "note": None}, "$inc": {"runs": 1}},
        )


async def run_repeats(service: RepeatService) -> None:
    while True:
        await asyncio.sleep(5)
        try:
            await service.tick()
        except Exception:
            logger.exception("Repeat scheduler failed")
