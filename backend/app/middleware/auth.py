from datetime import timezone

import jwt
from bson import ObjectId
from bson.errors import InvalidId
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import get_settings
from app.database import get_db
<<<<<<< HEAD
from app.models.constants import ROLE_RANK, normalize_role
=======
from app.models.constants import ROLE_RANK
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
from app.services import app_config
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
<<<<<<< HEAD
    user["role"] = normalize_role(user.get("role"))
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    user["_jti"] = claims["jti"]
    user["_exp"] = claims["exp"]
    user["_scope"] = claims.get("scope", "user")
    user["_aid"] = claims.get("aid")
    return user


APP_MARKER = "NexusConnectApp/"
APP_REQUIRED = "app_required"


def in_app(headers, hint: str | None = None) -> bool:
    if APP_MARKER in (headers.get("user-agent") or ""):
        return True
    return (headers.get("x-nexus-app") or hint) == "pwa"


async def ensure_app_access(headers, user: dict, hint: str | None = None) -> None:
    if user["role"] == "owner" or in_app(headers, hint):
        return
    if await app_config.get_app_only(get_db()):
        raise HTTPException(status_code=403, detail=APP_REQUIRED)


async def current_user(request: Request, creds: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict:
    if creds is None:
        raise _unauthorized()
    user = await authenticate_token(creds.credentials)
    if user["_scope"] != "user":
        raise HTTPException(status_code=403, detail="This token cannot be used for this endpoint")
    await ensure_app_access(request.headers, user)
    return user


async def agent_user(creds: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict:
    if creds is None:
        raise _unauthorized()
    user = await authenticate_token(creds.credentials)
    if user["_scope"] != "agent" or not user.get("_aid"):
        raise HTTPException(status_code=403, detail="A desktop agent token is required")
<<<<<<< HEAD
    if ROLE_RANK[user["role"]] < ROLE_RANK["user"]:
=======
    if ROLE_RANK[user["role"]] < ROLE_RANK["broadcaster"]:
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
        raise HTTPException(status_code=403, detail="Your role cannot send broadcasts")
    return user


def require_role(minimum: str):
    async def dependency(user: dict = Depends(current_user)) -> dict:
        if ROLE_RANK[user["role"]] < ROLE_RANK[minimum]:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return user

    return dependency
