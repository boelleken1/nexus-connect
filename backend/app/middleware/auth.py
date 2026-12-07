from datetime import timezone

import jwt
from bson import ObjectId
from bson.errors import InvalidId
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import get_settings
from app.database import get_db
from app.models.constants import ROLE_RANK
from app.utils.security import decode_token

bearer = HTTPBearer(auto_error=False)


def _unauthorized() -> HTTPException:
    return HTTPException(status_code=401, detail="Not authenticated", headers={"WWW-Authenticate": "Bearer"})


async def authenticate_token(token: str) -> dict:
    try:
        claims = decode_token(token, get_settings())
        oid = ObjectId(claims["sub"])
    except (jwt.PyJWTError, InvalidId, TypeError):
        raise _unauthorized()
    db = get_db()
    if await db.revokedTokens.find_one({"_id": claims["jti"]}, {"_id": 1}):
        raise _unauthorized()
    user = await db.users.find_one({"_id": oid})
    if not user or user.get("disabled"):
        raise _unauthorized()
    valid_after = user.get("tokensValidAfter")
    if valid_after is not None:
        if valid_after.tzinfo is None:
            valid_after = valid_after.replace(tzinfo=timezone.utc)
        if claims.get("iatMs", 0) < int(valid_after.timestamp() * 1000):
            raise _unauthorized()
    user["_jti"] = claims["jti"]
    user["_exp"] = claims["exp"]
    user["_scope"] = claims.get("scope", "user")
    user["_aid"] = claims.get("aid")
    return user


async def current_user(creds: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict:
    if creds is None:
        raise _unauthorized()
    user = await authenticate_token(creds.credentials)
    if user["_scope"] != "user":
        raise HTTPException(status_code=403, detail="This token cannot be used for this endpoint")
    return user


async def agent_user(creds: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict:
    if creds is None:
        raise _unauthorized()
    user = await authenticate_token(creds.credentials)
    if user["_scope"] != "agent" or not user.get("_aid"):
        raise HTTPException(status_code=403, detail="A desktop agent token is required")
    if ROLE_RANK[user["role"]] < ROLE_RANK["broadcaster"]:
        raise HTTPException(status_code=403, detail="Your role cannot send broadcasts")
    return user


def require_role(minimum: str):
    async def dependency(user: dict = Depends(current_user)) -> dict:
        if ROLE_RANK[user["role"]] < ROLE_RANK[minimum]:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return user

    return dependency


def accessible_server_ids(user: dict) -> list[str] | None:
    if ROLE_RANK[user["role"]] >= ROLE_RANK["admin"]:
        return None
    return list(user.get("serverIds", []))


def can_access(user: dict, server_id: str) -> bool:
    ids = accessible_server_ids(user)
    return ids is None or server_id in ids
