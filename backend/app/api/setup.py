from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import Field, field_validator
from pymongo.errors import DuplicateKeyError

from app.config import get_settings
from app.database import get_db
from app.dependencies import client_ip
from app.middleware.auth import require_role
from app.schemas.schemas import StrictModel, check_email, check_password
from app.services import app_config
from app.utils.audit import audit
from app.utils.security import create_token, hash_password

router = APIRouter(tags=["setup"])


class SetupRequest(StrictModel):
    username: str = Field(pattern=r"^[A-Za-z0-9_.-]{3,32}$")
    password: str = Field(max_length=128)
    email: str | None = Field(default=None, max_length=254)

    _password = field_validator("password")(check_password)
    _email = field_validator("email")(check_email)


class SsoSettings(StrictModel):
    googleClientId: str | None = Field(default=None, max_length=200)
    appleClientId: str | None = Field(default=None, max_length=200)
    appleRedirectUri: str | None = Field(default=None, max_length=300)
    allowSignup: bool = False
    discordClientId: str | None = Field(default=None, max_length=200)
    discordClientSecret: str | None = Field(default=None, max_length=200)
    discordRedirectUri: str | None = Field(default=None, max_length=300)


@router.get("/api/setup/status")
async def setup_status():
    return {"needed": not await get_db().users.count_documents({}, limit=1)}


@router.post("/api/setup", status_code=201)
async def run_setup(body: SetupRequest, request: Request):
    db = get_db()
    if await db.users.count_documents({}, limit=1):
        raise HTTPException(status_code=409, detail="Setup is already complete")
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
        "role": "developer",
        "serverIds": [],
        "disabled": False,
        "createdAt": datetime.now(timezone.utc),
        "lastLoginAt": datetime.now(timezone.utc),
    }
    if body.email:
        doc["email"] = body.email
        doc["emailLower"] = body.email.lower()
    res = await db.users.insert_one(doc)
    await audit(db, str(res.inserted_id), "setup.completed", ip=client_ip(request))
    token, expires = create_token(str(res.inserted_id), "developer", get_settings())
    from app.api.auth import user_out

    doc["_id"] = res.inserted_id
    return {"accessToken": token, "tokenType": "bearer", "expiresAt": expires, "user": user_out(doc)}


def sso_view(sso: dict) -> dict:
    return {
        "googleClientId": sso["googleClientId"],
        "appleClientId": sso["appleClientId"],
        "appleRedirectUri": sso["appleRedirectUri"],
        "allowSignup": sso["allowSignup"],
        "discordClientId": sso["discordClientId"],
        "discordRedirectUri": sso["discordRedirectUri"],
        "discordSecretSet": bool(sso["discordClientSecret"]),
    }


@router.get("/api/admin/sso")
async def get_sso(_: dict = Depends(require_role("admin"))):
    return sso_view(await app_config.get_sso(get_db(), get_settings()))


@router.put("/api/admin/sso")
async def put_sso(body: SsoSettings, request: Request, user: dict = Depends(require_role("admin"))):
    db = get_db()
    try:
        await app_config.save_sso(
            db,
            body.googleClientId,
            body.appleClientId,
            body.appleRedirectUri,
            body.allowSignup,
            body.discordClientId,
            body.discordClientSecret if "discordClientSecret" in body.model_fields_set else app_config.KEEP,
            body.discordRedirectUri,
        )
    except app_config.ConfigError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    await audit(db, str(user["_id"]), "settings.sso_updated", ip=client_ip(request))
    return sso_view(await app_config.get_sso(db, get_settings()))
