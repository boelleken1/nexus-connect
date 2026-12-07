import re
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request

from app.config import get_settings
from app.database import get_db
from app.dependencies import client_ip, get_hub
from app.middleware.auth import current_user, require_role
from app.models.constants import ROLE_RANK
from app.schemas.schemas import DiscordCallback, DiscordStart, LoginRequest, PasswordChange, SsoNonceRequest, SsoRequest, UserCreate, UserUpdate
from app.utils.audit import audit
from app.utils.mongo import HIDDEN_USER_FIELDS, public, safe_oid, to_oid
from app.services import app_config
from app.utils import discord, oidc
from app.utils.security import DUMMY_HASH, create_token, hash_password, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])

SSO_PROVIDERS = ("google", "apple", "discord")


def user_out(user: dict) -> dict:
    out = public(user, HIDDEN_USER_FIELDS)
    out["email"] = user.get("email")
    out["providers"] = sorted({i["provider"] for i in user.get("identities", [])})
    out["hasPassword"] = user.get("hasPassword", True)
    return out


async def provider_client_id(provider: str) -> str | None:
    sso = await app_config.get_sso(get_db(), get_settings())
    return sso["googleClientId"] if provider == "google" else sso["appleClientId"]


async def revoke(db, user: dict) -> None:
    await db.revokedTokens.update_one(
        {"_id": user["_jti"]},
        {"$set": {"expiresAt": datetime.fromtimestamp(user["_exp"], timezone.utc)}},
        upsert=True,
    )


async def check_credentials(db, username: str, password: str, ip: str | None, source: str = "web") -> dict:
    key = "emailLower" if "@" in username else "usernameLower"
    user = await db.users.find_one({key: username.strip().lower()})
    valid = await verify_password(password, user["passwordHash"] if user else DUMMY_HASH)
    if not user or not valid or user.get("disabled") or user.get("hasPassword") is False:
        await audit(db, None, "auth.login_failed", meta={"username": username[:32], "source": source}, ip=ip)
        raise HTTPException(status_code=401, detail="Invalid email, username or password")
    return user


@router.post("/login")
async def login(body: LoginRequest, request: Request):
    db = get_db()
    ip = client_ip(request)
    user = await check_credentials(db, body.username, body.password, ip)
    token, expires = create_token(str(user["_id"]), user["role"], get_settings())
    await db.users.update_one({"_id": user["_id"]}, {"$set": {"lastLoginAt": datetime.now(timezone.utc)}})
    await audit(db, str(user["_id"]), "auth.login", ip=ip)
    return {"accessToken": token, "tokenType": "bearer", "expiresAt": expires, "user": user_out(user)}


@router.get("/providers")
async def providers():
    sso = await app_config.get_sso(get_db(), get_settings())
    return {
        "email": True,
        "google": {"clientId": sso["googleClientId"]} if sso["googleClientId"] else None,
        "apple": (
            {"clientId": sso["appleClientId"], "redirectUri": sso["appleRedirectUri"]}
            if sso["appleClientId"] and sso["appleRedirectUri"]
            else None
        ),
        "discord": {"configured": True} if discord_ready(sso) else None,
        "signup": sso["allowSignup"],
    }


def discord_ready(sso: dict) -> bool:
    return bool(sso["discordClientId"] and sso["discordClientSecret"] and sso["discordRedirectUri"])


async def discord_config() -> dict:
    sso = await app_config.get_sso(get_db(), get_settings())
    if not discord_ready(sso):
        raise HTTPException(status_code=404, detail="Discord sign-in is not set up on this server")
    return sso


@router.post("/discord/start")
async def discord_start(body: DiscordStart):
    sso = await discord_config()
    state = secrets.token_urlsafe(32)
    expires = datetime.now(timezone.utc) + timedelta(seconds=get_settings().sso_nonce_ttl_seconds)
    await get_db().ssoNonces.insert_one({"_id": state, "provider": "discord", "purpose": body.purpose, "expiresAt": expires})
    return {"url": discord.authorize_url(sso["discordClientId"], sso["discordRedirectUri"], state)}


async def discord_identity(db, body: DiscordCallback, purpose: str, ip: str | None) -> oidc.Identity:
    sso = await discord_config()
    stored = await db.ssoNonces.find_one_and_delete({"_id": body.state, "provider": "discord", "purpose": purpose})
    expires = stored.get("expiresAt") if stored else None
    if expires is not None and expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    try:
        if not stored or expires is None or expires < datetime.now(timezone.utc):
            raise discord.DiscordError("Sign-in expired. Try again")
        return await discord.fetch_identity(
            body.code, sso["discordClientId"], sso["discordClientSecret"], sso["discordRedirectUri"]
        )
    except discord.DiscordError as exc:
        await audit(db, None, "auth.sso_failed", meta={"provider": "discord", "reason": str(exc)}, ip=ip)
        raise HTTPException(status_code=401, detail=str(exc)) from exc


@router.post("/sso/nonce")
async def sso_nonce(body: SsoNonceRequest):
    if not await provider_client_id(body.provider):
        raise HTTPException(status_code=404, detail=f"{body.provider.title()} sign-in is not set up on this server")
    nonce = secrets.token_urlsafe(32)
    expires = datetime.now(timezone.utc) + timedelta(seconds=get_settings().sso_nonce_ttl_seconds)
    await get_db().ssoNonces.insert_one({"_id": nonce, "provider": body.provider, "expiresAt": expires})
    return {"nonce": nonce}


async def verified_identity(db, body: SsoRequest, ip: str | None) -> oidc.Identity:
    client_id = await provider_client_id(body.provider)
    if not client_id:
        raise HTTPException(status_code=404, detail=f"{body.provider.title()} sign-in is not set up on this server")
    stored = await db.ssoNonces.find_one_and_delete({"_id": body.nonce, "provider": body.provider})
    expires = stored.get("expiresAt") if stored else None
    if expires is not None and expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    try:
        if not stored or expires is None or expires < datetime.now(timezone.utc):
            raise oidc.OidcError("Sign-in expired. Try again")
        identity = await oidc.verify_id_token(body.provider, body.idToken, client_id)
        if not identity.nonce or not secrets.compare_digest(identity.nonce, body.nonce):
            raise oidc.OidcError("Invalid sign-in token")
    except oidc.OidcError as exc:
        await audit(db, None, "auth.sso_failed", meta={"provider": body.provider, "reason": str(exc)}, ip=ip)
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    return identity


def unique_username(base: str, taken: set[str]) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_.-]", "", base)[:24] or "user"
    if len(cleaned) < 3:
        cleaned = (cleaned + "user")[:8]
    candidate = cleaned
    while candidate.lower() in taken:
        candidate = f"{cleaned[:24]}{secrets.randbelow(9000) + 1000}"
    return candidate


@router.post("/sso/login")
async def sso_login(body: SsoRequest, request: Request):
    db = get_db()
    ip = client_ip(request)
    identity = await verified_identity(db, body, ip)
    return await sign_in_identity(db, identity, ip)


@router.post("/discord/login")
async def discord_login(body: DiscordCallback, request: Request):
    db = get_db()
    ip = client_ip(request)
    identity = await discord_identity(db, body, "login", ip)
    return await sign_in_identity(db, identity, ip)


async def sign_in_identity(db, identity: oidc.Identity, ip: str | None) -> dict:
    link = {"provider": identity.provider, "sub": identity.subject}
    user = await db.users.find_one({"identities": {"$elemMatch": link}})
    if not user and identity.email and identity.email_verified:
        user = await db.users.find_one({"emailLower": identity.email.lower()})
        if user and any(i["provider"] == identity.provider for i in user.get("identities", [])):
            user = None
            await audit(db, None, "auth.sso_failed", meta={"provider": identity.provider, "reason": "identity_mismatch"}, ip=ip)
            raise HTTPException(status_code=403, detail="This email is already linked to a different account at that provider")
        if user:
            await db.users.update_one({"_id": user["_id"]}, {"$push": {"identities": link}})
    if not user:
        sso = await app_config.get_sso(db, get_settings())
        if not (sso["allowSignup"] and identity.email and identity.email_verified):
            await audit(db, None, "auth.sso_unlinked", meta={"provider": identity.provider}, ip=ip)
            raise HTTPException(
                status_code=403,
                detail=f"No Nexus Connect account is linked to this {identity.provider.title()} account. Ask an admin to add your email address.",
            )
        taken = {u["usernameLower"] async for u in db.users.find({}, {"usernameLower": 1})}
        username = unique_username(identity.email.split("@")[0], taken)
        doc = {
            "username": username,
            "usernameLower": username.lower(),
            "email": identity.email,
            "emailLower": identity.email.lower(),
            "passwordHash": await hash_password(secrets.token_urlsafe(32)),
            "hasPassword": False,
            "identities": [link],
            "role": "viewer",
            "serverIds": [],
            "disabled": False,
            "createdAt": datetime.now(timezone.utc),
            "lastLoginAt": None,
        }
        res = await db.users.insert_one(doc)
        doc["_id"] = res.inserted_id
        user = doc
        await audit(db, str(user["_id"]), "user.sso_signup", meta={"provider": identity.provider}, ip=ip)
    if user.get("disabled"):
        await audit(db, str(user["_id"]), "auth.sso_failed", meta={"provider": identity.provider, "reason": "disabled"}, ip=ip)
        raise HTTPException(status_code=403, detail="This account is disabled")
    token, expires = create_token(str(user["_id"]), user["role"], get_settings())
    await db.users.update_one({"_id": user["_id"]}, {"$set": {"lastLoginAt": datetime.now(timezone.utc)}})
    await audit(db, str(user["_id"]), "auth.login", meta={"provider": identity.provider}, ip=ip)
    fresh = await db.users.find_one({"_id": user["_id"]})
    return {"accessToken": token, "tokenType": "bearer", "expiresAt": expires, "user": user_out(fresh)}


@router.post("/sso/link")
async def sso_link(body: SsoRequest, request: Request, user: dict = Depends(current_user)):
    db = get_db()
    ip = client_ip(request)
    identity = await verified_identity(db, body, ip)
    return await link_identity(db, user, identity, ip)


@router.post("/discord/link")
async def discord_link(body: DiscordCallback, request: Request, user: dict = Depends(current_user)):
    db = get_db()
    ip = client_ip(request)
    identity = await discord_identity(db, body, "link", ip)
    return await link_identity(db, user, identity, ip)


async def link_identity(db, user: dict, identity: oidc.Identity, ip: str | None) -> dict:
    owner = await db.users.find_one({"identities": {"$elemMatch": {"provider": identity.provider, "sub": identity.subject}}})
    if owner and owner["_id"] != user["_id"]:
        raise HTTPException(status_code=409, detail="That account is already linked to another Nexus Connect user")
    if any(i["provider"] == identity.provider for i in user.get("identities", [])):
        raise HTTPException(status_code=409, detail=f"A {identity.provider.title()} account is already linked. Unlink it first")
    await db.users.update_one(
        {"_id": user["_id"]}, {"$push": {"identities": {"provider": identity.provider, "sub": identity.subject}}}
    )
    await audit(db, str(user["_id"]), "auth.sso_linked", meta={"provider": identity.provider}, ip=ip)
    return user_out(await db.users.find_one({"_id": user["_id"]}))


@router.delete("/sso/{provider}")
async def sso_unlink(provider: str, request: Request, user: dict = Depends(current_user)):
    db = get_db()
    if provider not in SSO_PROVIDERS:
        raise HTTPException(status_code=404, detail="Unknown sign-in provider")
    if user.get("hasPassword") is False and {i["provider"] for i in user.get("identities", [])} == {provider}:
        raise HTTPException(status_code=400, detail="This is your only way to sign in, so it cannot be unlinked")
    await db.users.update_one({"_id": user["_id"]}, {"$pull": {"identities": {"provider": provider}}})
    await audit(db, str(user["_id"]), "auth.sso_unlinked_by_user", meta={"provider": provider}, ip=client_ip(request))
    return user_out(await db.users.find_one({"_id": user["_id"]}))


@router.post("/logout", status_code=204)
async def logout(request: Request, user: dict = Depends(current_user), hub=Depends(get_hub)):
    db = get_db()
    await revoke(db, user)
    await hub.drop_user(str(user["_id"]))
    await audit(db, str(user["_id"]), "auth.logout", ip=client_ip(request))


@router.get("/me")
async def me(user: dict = Depends(current_user)):
    return user_out(user)


@router.post("/password", status_code=204)
async def change_password(
    body: PasswordChange, request: Request, user: dict = Depends(current_user), hub=Depends(get_hub)
):
    db = get_db()
    if not await verify_password(body.currentPassword, user["passwordHash"]):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    await db.users.update_one(
        {"_id": user["_id"]},
        {
            "$set": {
                "passwordHash": await hash_password(body.newPassword),
                "tokensValidAfter": datetime.now(timezone.utc),
            }
        },
    )
    await revoke(db, user)
    await hub.drop_user(str(user["_id"]))
    await request.app.state.agent_hub.drop_user(str(user["_id"]))
    await audit(db, str(user["_id"]), "auth.password_changed", ip=client_ip(request))


@router.get("/users")
async def list_users(_: dict = Depends(require_role("admin"))):
    users = await get_db().users.find({}).sort("usernameLower", 1).to_list(1000)
    return [user_out(u) for u in users]


@router.post("/users", status_code=201)
async def create_user(body: UserCreate, request: Request, actor: dict = Depends(require_role("admin"))):
    db = get_db()
    if ROLE_RANK[body.role] > ROLE_RANK[actor["role"]] or (body.role == "developer" and actor["role"] != "developer"):
        raise HTTPException(status_code=403, detail="You cannot assign a role above your own")
    if await db.users.find_one({"usernameLower": body.username.lower()}, {"_id": 1}):
        raise HTTPException(status_code=409, detail="Username is already taken")
    if body.email and await db.users.find_one({"emailLower": body.email.lower()}, {"_id": 1}):
        raise HTTPException(status_code=409, detail="Email is already used by another user")
    doc = {
        "username": body.username,
        "usernameLower": body.username.lower(),
        "passwordHash": await hash_password(body.password),
        "hasPassword": True,
        "identities": [],
        "role": body.role,
        "serverIds": [s for s in body.serverIds if safe_oid(s)],
        "disabled": False,
        "createdAt": datetime.now(timezone.utc),
        "lastLoginAt": None,
    }
    if body.email:
        doc["email"] = body.email
        doc["emailLower"] = body.email.lower()
    res = await db.users.insert_one(doc)
    doc["_id"] = res.inserted_id
    await audit(db, str(actor["_id"]), "user.create", str(res.inserted_id), {"role": body.role}, client_ip(request))
    return user_out(doc)


@router.patch("/users/{user_id}")
async def update_user(
    user_id: str,
    body: UserUpdate,
    request: Request,
    actor: dict = Depends(require_role("admin")),
    hub=Depends(get_hub),
):
    db = get_db()
    target = await db.users.find_one({"_id": to_oid(user_id)})
    if not target:
        raise HTTPException(status_code=404, detail="User not found")
    if ROLE_RANK[target["role"]] > ROLE_RANK[actor["role"]]:
        raise HTTPException(status_code=403, detail="You cannot modify a user above your own role")
    changes = body.model_dump(exclude_unset=True)
    if "role" in changes and (ROLE_RANK[changes["role"]] > ROLE_RANK[actor["role"]]):
        raise HTTPException(status_code=403, detail="You cannot assign a role above your own")
    if str(target["_id"]) == str(actor["_id"]) and (changes.get("disabled") or ("role" in changes and changes["role"] != target["role"])):
        raise HTTPException(status_code=400, detail="You cannot disable or change the role of your own account")
    if "serverIds" in changes:
        changes["serverIds"] = [s for s in changes["serverIds"] if safe_oid(s)]
    if "email" in changes:
        email = changes.pop("email")
        if email:
            clash = await db.users.find_one({"emailLower": email.lower(), "_id": {"$ne": target["_id"]}}, {"_id": 1})
            if clash:
                raise HTTPException(status_code=409, detail="Email is already used by another user")
            changes.update(email=email, emailLower=email.lower())
    if not changes:
        return user_out(target)
    await db.users.update_one({"_id": target["_id"]}, {"$set": changes})
    await hub.drop_user(user_id)
    await request.app.state.agent_hub.drop_user(user_id)
    await audit(db, str(actor["_id"]), "user.update", user_id, {"fields": list(changes)}, client_ip(request))
    return user_out(await db.users.find_one({"_id": target["_id"]}))
