import logging

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo import ASCENDING, DESCENDING

from app.config import Settings

logger = logging.getLogger("nexus.db")

_client: AsyncIOMotorClient | None = None
_db: AsyncIOMotorDatabase | None = None


def init_db(settings: Settings) -> None:
    global _client, _db
    _client = AsyncIOMotorClient(settings.mongo_uri, tz_aware=True, serverSelectionTimeoutMS=5000)
    _db = _client[settings.mongo_db]


def get_db() -> AsyncIOMotorDatabase:
    if _db is None:
        raise RuntimeError("Database not initialised")
    return _db


async def close_db() -> None:
    if _client is not None:
        _client.close()


async def ensure_indexes(db: AsyncIOMotorDatabase) -> None:
    await db.users.create_index("usernameLower", unique=True)
    await db.users.create_index(
        "emailLower", unique=True, partialFilterExpression={"emailLower": {"$type": "string"}}
    )
    await db.ssoNonces.create_index("expiresAt", expireAfterSeconds=0)
    await db.invites.create_index("emailLower", unique=True)
    await db.agentPairs.create_index("expiresAt", expireAfterSeconds=0)
    await db.agentDevices.create_index("expiresAt", expireAfterSeconds=0)
    await db.agentDevices.create_index("agentId")
    await db.broadcasts.create_index("senderId")
    await db.broadcasts.create_index("status")
    await db.broadcasts.create_index([("createdAt", DESCENDING)])
    await db.presets.create_index("title")
    await db.auditLogs.create_index([("at", DESCENDING)])
    await db.auditLogs.create_index("actor")
    await db.settings.create_index("userId", unique=True)
<<<<<<< HEAD
    await db.achievements.create_index([("userId", ASCENDING), ("achievementId", ASCENDING)], unique=True)
    await db.eggProgress.create_index([("userId", ASCENDING), ("key", ASCENDING)], unique=True)
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    await db.agents.create_index("userId")
    await db.agentJobs.create_index([("userId", ASCENDING), ("status", ASCENDING)])
    await db.agentJobs.create_index("broadcastId")
    await db.agentJobs.create_index([("status", ASCENDING), ("expiresAt", ASCENDING)])
    await db.revokedTokens.create_index("expiresAt", expireAfterSeconds=0)
    logger.info("Indexes ensured")
