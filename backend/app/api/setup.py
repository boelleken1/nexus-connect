from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Request
from pydantic import Field, field_validator
from pymongo.errors import DuplicateKeyError

from app.config import get_settings
from app.database import get_db
from app.dependencies import client_ip
from app.schemas.schemas import StrictModel, check_email, check_password
<<<<<<< HEAD
from app.services import app_config, shell_bridge
=======
from app.services import app_config
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
from app.utils.audit import audit
from app.utils.security import create_token, hash_password

router = APIRouter(tags=["setup"])

LOOPBACK = {"127.0.0.1", "::1", "localhost"}
FORWARD_HEADERS = ("x-forwarded-for", "forwarded", "cf-connecting-ip", "x-real-ip")


class SetupRequest(StrictModel):
    username: str = Field(pattern=r"^[A-Za-z0-9_.-]{3,32}$")
    password: str = Field(max_length=128)
    email: str | None = Field(default=None, max_length=254)

    _password = field_validator("password")(check_password)
    _email = field_validator("email")(check_email)


def from_this_computer(request: Request) -> bool:
    host = request.client.host if request.client else ""
    if any(request.headers.get(h) for h in FORWARD_HEADERS):
        return False
    if host in LOOPBACK:
        return True
    return host == "testclient" and not get_settings().is_production


@router.get("/api/setup/status")
async def setup_status(request: Request):
    needed = not await get_db().users.count_documents({}, limit=1)
<<<<<<< HEAD
    allowed = from_this_computer(request)
    can_join = bool(needed and allowed and shell_bridge.get() is not None and shell_bridge.get().can_join())
    return {"needed": needed, "allowed": allowed, "canJoin": can_join}
=======
    return {"needed": needed, "allowed": from_this_computer(request)}
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d


@router.post("/api/setup", status_code=201)
async def run_setup(body: SetupRequest, request: Request):
    db = get_db()
    if await db.users.count_documents({}, limit=1):
        raise HTTPException(status_code=409, detail="Setup is already complete")
    if not from_this_computer(request):
        raise HTTPException(status_code=403, detail="The first owner account can only be created on the computer that runs this server")
    try:
        await db.appConfig.insert_one({"_id": app_config.SETUP_ID, "at": datetime.now(timezone.utc)})
    except DuplicateKeyError:
        raise HTTPException(status_code=409, detail="Setup is already complete") from None
    doc = {
        "username": body.username,
        "usernameLower": body.username.lower(),
        "passwordHash": await hash_password(body.password),
        "hasPassword": True,
        "identities": [],
        "role": "owner",
        "disabled": False,
        "createdAt": datetime.now(timezone.utc),
        "lastLoginAt": datetime.now(timezone.utc),
    }
    if body.email:
        doc.update(email=body.email, emailLower=body.email.lower(), emailVerified=True)
    res = await db.users.insert_one(doc)
    await audit(db, str(res.inserted_id), "setup.completed", ip=client_ip(request))
    token, expires = create_token(str(res.inserted_id), "owner", get_settings())
    from app.api.auth import user_out

    doc["_id"] = res.inserted_id
    return {"accessToken": token, "tokenType": "bearer", "expiresAt": expires, "user": user_out(doc)}
