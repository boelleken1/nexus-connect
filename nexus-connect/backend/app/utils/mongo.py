from datetime import datetime, timezone

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import HTTPException

HIDDEN_USER_FIELDS = ("passwordHash", "usernameLower", "emailLower", "identities", "hasPassword", "_jti", "_exp")


def safe_oid(value: str) -> ObjectId | None:
    try:
        return ObjectId(value)
    except (InvalidId, TypeError):
        return None


def to_oid(value: str) -> ObjectId:
    oid = safe_oid(value)
    if oid is None:
        raise HTTPException(status_code=404, detail="Not found")
    return oid


def public(doc: dict | None, hide: tuple[str, ...] = ()) -> dict | None:
    if doc is None:
        return None
    out = {k: v for k, v in doc.items() if k not in hide}
    out["id"] = str(out.pop("_id"))
    for key, value in out.items():
        if isinstance(value, datetime) and value.tzinfo is None:
            out[key] = value.replace(tzinfo=timezone.utc)
    return out
