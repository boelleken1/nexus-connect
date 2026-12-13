import asyncio
import time
import uuid
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.config import Settings


def _hash(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt(12)).decode()


def _verify(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode(), hashed.encode())
    except ValueError:
        return False


DUMMY_HASH = _hash("not-a-real-password")


async def hash_password(password: str) -> str:
    return await asyncio.to_thread(_hash, password)


async def verify_password(password: str, hashed: str) -> bool:
    return await asyncio.to_thread(_verify, password, hashed)


def create_token(
    user_id: str,
    role: str,
    settings: Settings,
    scope: str = "user",
    agent_id: str | None = None,
) -> tuple[str, datetime]:
    minutes = settings.agent_token_expire_minutes if scope == "agent" else settings.jwt_expire_minutes
    expires = datetime.now(timezone.utc) + timedelta(minutes=minutes)
    payload = {
        "sub": user_id,
        "role": role,
        "scope": scope,
        "jti": uuid.uuid4().hex,
        "iat": datetime.now(timezone.utc),
        "iatMs": int(time.time() * 1000),
        "exp": expires,
    }
    if agent_id:
        payload["aid"] = agent_id
    return jwt.encode(payload, settings.jwt_secret, algorithm="HS256"), expires


def decode_token(token: str, settings: Settings) -> dict:
    return jwt.decode(
        token,
        settings.jwt_secret,
        algorithms=["HS256"],
        options={"require": ["exp", "sub", "jti"]},
    )
