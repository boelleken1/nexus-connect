from typing import Literal

from fastapi import APIRouter, Depends, Query

from app.api.broadcasts import Status, build_query
from app.database import get_db
from app.middleware.auth import current_user
from app.utils.mongo import public

router = APIRouter(prefix="/api/history", tags=["history"])


@router.get("")
async def history(
    q: str | None = Query(default=None, max_length=100),
    serverId: str | None = Query(default=None, max_length=64),
    status: Status | None = None,
    senderId: str | None = Query(default=None, max_length=64),
    sort: Literal["asc", "desc"] = "desc",
    page: int = Query(default=1, ge=1, le=10000),
    pageSize: int = Query(default=25, ge=1, le=100),
    user: dict = Depends(current_user),
):
    query = build_query(user, serverId, status, senderId, q)
    col = get_db().broadcasts
    total = await col.count_documents(query)
    docs = (
        await col.find(query)
        .sort("createdAt", 1 if sort == "asc" else -1)
        .skip((page - 1) * pageSize)
        .limit(pageSize)
        .to_list(pageSize)
    )
    return {"items": [public(d) for d in docs], "total": total, "page": page, "pageSize": pageSize}


@router.get("/senders")
async def senders(user: dict = Depends(current_user)):
    rows = await get_db().broadcasts.aggregate(
        [
            {"$match": build_query(user)},
            {"$group": {"_id": "$senderId", "name": {"$last": "$senderName"}}},
            {"$sort": {"name": 1}},
            {"$limit": 200},
        ]
    ).to_list(200)
    return [{"id": r["_id"], "name": r["name"]} for r in rows]
