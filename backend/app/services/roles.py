from app.models.constants import normalize_role


async def migrate_roles(db) -> None:
    owners = await db.users.find({"role": {"$in": ["owner", "developer"]}}).sort("createdAt", 1).to_list(1000)
    keep = owners[0]["_id"] if owners else None
    async for user in db.users.find({}, {"role": 1}):
        wanted = "owner" if user["_id"] == keep else "user"
        if user.get("role") != wanted:
            await db.users.update_one({"_id": user["_id"]}, {"$set": {"role": wanted}})
    await db.invites.update_many({"role": {"$ne": "user"}}, {"$set": {"role": "user"}})


def clean_role(value) -> str:
    return normalize_role(value)
