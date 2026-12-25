import hashlib
from datetime import datetime, timezone

from motor.motor_asyncio import AsyncIOMotorDatabase

FINAL_CODE_SHA256 = hashlib.sha256(b"WALTERANDZT").hexdigest()

ACHIEVEMENTS: dict[str, dict] = {
    "first_contact": {"theme": "golden"},
    "retro_revival": {"theme": "retro"},
    "konami_secret": {"theme": None},
    "curious_explorer": {"theme": None},
    "developers_access": {"theme": None},
    "hidden_frequency": {"theme": "aurora"},
    "ghost_in_the_machine": {"theme": "ghost"},
    "forgotten_message": {"theme": None},
    "the_matrix": {"theme": "matrix"},
    "digital_archaeologist": {"theme": "legacy"},
    "beyond_the_application": {"theme": "beyond"},
    "digital_time_traveller": {"theme": "nostalgia"},
    "final_secret": {"theme": None},
}

CLIENT_UNLOCKABLE = {
    "first_contact",
    "retro_revival",
    "konami_secret",
    "curious_explorer",
    "developers_access",
    "hidden_frequency",
    "forgotten_message",
    "the_matrix",
    "digital_archaeologist",
    "digital_time_traveller",
}

FINAL_REQUIRES = [k for k in ACHIEVEMENTS if k not in ("final_secret", "digital_time_traveller")]

PROGRESS_KEYS = {"beyond.app", "beyond.agent"}

THEME_FREE = {"normal", "christmas"}


def theme_for(achievement_id: str) -> str | None:
    return ACHIEVEMENTS[achievement_id]["theme"]


async def unlocked(db: AsyncIOMotorDatabase, user_id: str) -> dict[str, str]:
    out: dict[str, str] = {}
    async for doc in db.achievements.find({"userId": user_id}):
        out[doc["achievementId"]] = doc["unlockedAt"].isoformat()
    return out


async def unlock(db: AsyncIOMotorDatabase, user_id: str, achievement_id: str) -> dict | None:
    if achievement_id not in ACHIEVEMENTS:
        return None
    now = datetime.now(timezone.utc)
    result = await db.achievements.update_one(
        {"userId": user_id, "achievementId": achievement_id},
        {"$setOnInsert": {"unlockedAt": now}},
        upsert=True,
    )
    if result.upserted_id is None:
        return None
    return {"id": achievement_id, "unlockedAt": now.isoformat(), "theme": theme_for(achievement_id)}


async def has_progress(db: AsyncIOMotorDatabase, user_id: str, key: str) -> bool:
    return await db.eggProgress.find_one({"userId": user_id, "key": key}) is not None


async def add_progress(db: AsyncIOMotorDatabase, user_id: str, key: str) -> dict | None:
    if key not in PROGRESS_KEYS:
        return None
    await db.eggProgress.update_one(
        {"userId": user_id, "key": key},
        {"$setOnInsert": {"at": datetime.now(timezone.utc)}},
        upsert=True,
    )
    if key.startswith("beyond.") and all([await has_progress(db, user_id, k) for k in ("beyond.app", "beyond.agent")]):
        return await unlock(db, user_id, "beyond_the_application")
    return None


def final_code_ok(code: str) -> bool:
    cleaned = "".join(ch for ch in code.upper() if ch.isalpha())
    return hashlib.sha256(cleaned.encode()).hexdigest() == FINAL_CODE_SHA256


async def unlocked_themes(db: AsyncIOMotorDatabase, user_id: str) -> list[str]:
    got = await unlocked(db, user_id)
    return sorted(THEME_FREE | {theme_for(a) for a in got if theme_for(a)})
