import hashlib
import re
import secrets
from datetime import datetime, timedelta, timezone

from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, HTTPException, Request

from app.config import get_settings
from app.database import get_db
from app.dependencies import client_ip, get_hub
from app.middleware.auth import current_user, ensure_app_access, in_app, require_role
from app.models.constants import ROLE_RANK
from app.schemas.schemas import (
    USERNAME_PATTERN,
    InviteCreate,
    LoginRequest,
    OAuthCallback,
    OAuthStart,
    PasswordChange,
    ProfileUpdate,
<<<<<<< HEAD
    safe_display_name,
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    TransferOwnership,
    UserUpdate,
)
from app.services import app_config
from app.utils import discord, google, identity as ident
from app.utils.audit import audit
from app.utils.mongo import HIDDEN_USER_FIELDS, public, to_oid
from app.utils.security import DUMMY_HASH, create_token, hash_password, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])

OAUTH = {"google": google, "discord": discord}
SSO_PROVIDERS = ("google", "discord")
CODE_MINUTES = 15
CODE_ATTEMPTS = 5
HIDDEN = HIDDEN_USER_FIELDS + ("verifyCodeHash", "verifyExpires", "verifyAttempts", "verifySentAt")


def user_out(user: dict) -> dict:
    out = public(user, HIDDEN)
    out["email"] = user.get("email")
    out["providers"] = sorted({i["provider"] for i in user.get("identities", [])})
    out["hasPassword"] = user.get("hasPassword", True)
    out["emailVerified"] = user.get("emailVerified", True)
    out["displayName"] = user.get("displayName")
    out["avatar"] = user.get("avatar")
    return out


def aware(value: datetime | None) -> datetime | None:
    if value is not None and value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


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


async def issue_login(db, user: dict, ip: str | None, meta: dict | None = None) -> dict:
    token, expires = create_token(str(user["_id"]), user["role"], get_settings())
    await db.users.update_one({"_id": user["_id"]}, {"$set": {"lastLoginAt": datetime.now(timezone.utc)}})
    await audit(db, str(user["_id"]), "auth.login", meta=meta, ip=ip)
    fresh = await db.users.find_one({"_id": user["_id"]})
    return {"accessToken": token, "tokenType": "bearer", "expiresAt": expires, "user": user_out(fresh)}


@router.post("/login")
async def login(body: LoginRequest, request: Request):
    db = get_db()
    ip = client_ip(request)
    user = await check_credentials(db, body.username, body.password, ip)
    await ensure_app_access(request.headers, user)
    return await issue_login(db, user, ip)


def oauth_ready(sso: dict, provider: str) -> bool:
    return bool(sso[f"{provider}ClientId"] and sso[f"{provider}ClientSecret"])


@router.get("/providers")
async def providers(request: Request):
    db = get_db()
    sso = await app_config.get_sso(db, get_settings())
    return {
        "google": {"configured": True} if oauth_ready(sso, "google") else None,
        "discord": {"configured": True} if oauth_ready(sso, "discord") else None,
        "signup": sso["allowSignup"],
        "appOnly": await app_config.get_app_only(db),
        "inApp": in_app(request.headers, request.headers.get("x-nexus-app")),
    }


@router.get("/username-available")
async def username_available(username: str = ""):
    name = username.strip()
    if not USERNAME_PATTERN.match(name):
        return {"valid": False, "available": False, "reason": "Use 3 to 32 letters, numbers, dots, dashes or underscores. No spaces."}
    taken = await get_db().users.find_one({"usernameLower": name.lower()}, {"_id": 1})
    return {"valid": True, "available": not taken, "reason": "That username is already taken" if taken else None}


async def oauth_config(provider: str) -> dict:
    if provider not in OAUTH:
        raise HTTPException(status_code=404, detail="Unknown sign-in provider")
    sso = await app_config.get_sso(get_db(), get_settings())
    if not oauth_ready(sso, provider):
        raise HTTPException(status_code=404, detail=f"{provider.title()} sign-in is not set up on this server")
    return sso


def resolve_redirect(sso: dict, provider: str, requested: str | None) -> str:
    saved = sso[f"{provider}RedirectUri"]
    if saved:
        return saved
    if not requested:
        raise HTTPException(status_code=422, detail="The redirect address is missing")
    try:
        clean = app_config.clean_redirect(requested, "redirect address")
    except app_config.ConfigError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    parts = urlsplit(clean or "")
    if parts.path != f"/auth/{provider}" or parts.query:
        raise HTTPException(status_code=422, detail=f"The redirect address must end in /auth/{provider}")
    return clean


@router.post("/oauth/{provider}/start")
async def oauth_start(provider: str, body: OAuthStart):
    sso = await oauth_config(provider)
    redirect = resolve_redirect(sso, provider, body.redirectUri)
    state = secrets.token_urlsafe(32)
    expires = datetime.now(timezone.utc) + timedelta(seconds=get_settings().sso_nonce_ttl_seconds)
    await get_db().ssoNonces.insert_one(
        {"_id": state, "provider": provider, "purpose": body.purpose, "redirectUri": redirect, "expiresAt": expires}
    )
    url = OAUTH[provider].authorize_url(sso[f"{provider}ClientId"], redirect, state)
    return {"url": url, "redirectUri": redirect}


async def oauth_identity(db, provider: str, body: OAuthCallback, purpose: str, ip: str | None) -> ident.Identity:
    sso = await oauth_config(provider)
    stored = await db.ssoNonces.find_one_and_delete({"_id": body.state, "provider": provider, "purpose": purpose})
    expires = aware(stored.get("expiresAt")) if stored else None
    try:
        if not stored or expires is None or expires < datetime.now(timezone.utc):
            raise ident.ProviderError("Sign-in expired. Try again")
        return await OAUTH[provider].fetch_identity(
            body.code, sso[f"{provider}ClientId"], sso[f"{provider}ClientSecret"], stored["redirectUri"]
        )
    except ident.ProviderError as exc:
        await audit(db, None, "auth.sso_failed", meta={"provider": provider, "reason": str(exc)}, ip=ip)
        raise HTTPException(status_code=401, detail=str(exc)) from exc


@router.post("/oauth/{provider}/login")
async def oauth_login(provider: str, body: OAuthCallback, request: Request):
    db = get_db()
    ip = client_ip(request)
    identity = await oauth_identity(db, provider, body, "login", ip)
    return await sign_in_identity(db, identity, ip, request)


@router.post("/oauth/{provider}/link")
async def oauth_link(provider: str, body: OAuthCallback, request: Request, user: dict = Depends(current_user)):
    db = get_db()
    ip = client_ip(request)
    identity = await oauth_identity(db, provider, body, "link", ip)
    return await link_identity(db, user, identity, ip)


def unique_username(base: str, taken: set[str]) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_.-]", "", base)[:24] or "user"
    if len(cleaned) < 3:
        cleaned = (cleaned + "user")[:8]
    candidate = cleaned
    while candidate.lower() in taken:
        candidate = f"{cleaned[:24]}{secrets.randbelow(9000) + 1000}"
    return candidate


async def sign_in_identity(db, identity: ident.Identity, ip: str | None, request: Request) -> dict:
    link = {"provider": identity.provider, "sub": identity.subject}
    user = await db.users.find_one({"identities": {"$elemMatch": link}})
<<<<<<< HEAD
    if not user:
        sso = await app_config.get_sso(db, get_settings())
        invite = None
        if identity.provider == "discord" and identity.handle:
            invite = await db.invites.find_one({"handleLower": identity.handle})
=======
    if not user and identity.email and identity.email_verified:
        user = await db.users.find_one({"emailLower": identity.email.lower()})
        if user and user.get("emailVerified") is False:
            user = None
        if user and any(i["provider"] == identity.provider for i in user.get("identities", [])):
            await audit(db, None, "auth.sso_failed", meta={"provider": identity.provider, "reason": "identity_mismatch"}, ip=ip)
            raise HTTPException(status_code=403, detail="This email is already linked to a different account at that provider")
        if user:
            await db.users.update_one({"_id": user["_id"]}, {"$push": {"identities": link}})
    if not user:
        sso = await app_config.get_sso(db, get_settings())
        invite = None
        if identity.email and identity.email_verified:
            invite = await db.invites.find_one({"emailLower": identity.email.lower()})
        verified = bool(identity.email and identity.email_verified)
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
        if not (sso["allowSignup"] or invite):
            await audit(db, None, "auth.sso_unlinked", meta={"provider": identity.provider}, ip=ip)
            raise HTTPException(
                status_code=403,
<<<<<<< HEAD
                detail="New accounts are closed. Ask the owner to invite your Discord username, or to allow sign-up in Settings.",
            )
        taken = {u["usernameLower"] async for u in db.users.find({}, {"usernameLower": 1})}
        username = unique_username(identity.name or identity.handle or "", taken)
=======
                detail="New accounts are closed. Ask the owner to invite the email address of your account, or to allow sign-up in Settings.",
            )
        taken = {u["usernameLower"] async for u in db.users.find({}, {"usernameLower": 1})}
        base = identity.email.split("@")[0] if verified else (identity.name or "")
        username = unique_username(base, taken)
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
        doc = {
            "username": username,
            "usernameLower": username.lower(),
            "passwordHash": await hash_password(secrets.token_urlsafe(32)),
            "hasPassword": False,
            "identities": [link],
<<<<<<< HEAD
            "role": "user",
=======
            "role": invite["role"] if invite else "viewer",
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
            "disabled": False,
            "createdAt": datetime.now(timezone.utc),
            "lastLoginAt": None,
        }
<<<<<<< HEAD
        if identity.provider == "discord" and identity.handle:
            doc["discordLower"] = identity.handle
        cleaned_name = safe_display_name(identity.name) if identity.name else ""
        if cleaned_name:
            doc["displayName"] = cleaned_name
=======
        if verified:
            doc.update(email=identity.email, emailLower=identity.email.lower(), emailVerified=True)
        if identity.name:
            doc["displayName"] = identity.name[:40]
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
        res = await db.users.insert_one(doc)
        doc["_id"] = res.inserted_id
        user = doc
        if invite:
            await db.invites.delete_one({"_id": invite["_id"]})
        await audit(db, str(user["_id"]), "user.sso_signup", meta={"provider": identity.provider}, ip=ip)
    if user.get("disabled"):
        await audit(db, str(user["_id"]), "auth.sso_failed", meta={"provider": identity.provider, "reason": "disabled"}, ip=ip)
        raise HTTPException(status_code=403, detail="This account is disabled")
    await ensure_app_access(request.headers, user)
    return await issue_login(db, user, ip, {"provider": identity.provider})


async def link_identity(db, user: dict, identity: ident.Identity, ip: str | None) -> dict:
    owner = await db.users.find_one({"identities": {"$elemMatch": {"provider": identity.provider, "sub": identity.subject}}})
    if owner and owner["_id"] != user["_id"]:
        raise HTTPException(status_code=409, detail="That account is already linked to another Nexus Connect user")
    if any(i["provider"] == identity.provider for i in user.get("identities", [])):
        raise HTTPException(status_code=409, detail=f"A {identity.provider.title()} account is already linked. Unlink it first")
<<<<<<< HEAD
    changes: dict = {"$push": {"identities": {"provider": identity.provider, "sub": identity.subject}}}
    if identity.provider == "discord" and identity.handle:
        changes["$set"] = {"discordLower": identity.handle}
    await db.users.update_one({"_id": user["_id"]}, changes)
=======
    await db.users.update_one(
        {"_id": user["_id"]}, {"$push": {"identities": {"provider": identity.provider, "sub": identity.subject}}}
    )
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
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


async def confirm_actor_password(actor: dict, password: str | None) -> None:
    if not password or not await verify_password(password, actor["passwordHash"]):
        raise HTTPException(status_code=403, detail="Enter your own password to confirm this change")


def invite_out(doc: dict) -> dict:
    return {
        "id": str(doc["_id"]),
<<<<<<< HEAD
        "discord": doc["handle"],
        "role": doc["role"],
        "invitedByName": doc.get("invitedByName"),
        "createdAt": doc.get("createdAt"),
=======
        "email": doc["email"],
        "role": doc["role"],
        "invitedByName": doc.get("invitedByName"),
        "createdAt": doc.get("createdAt"),
        "emailed": doc.get("emailed", False),
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    }


@router.get("/users")
<<<<<<< HEAD
async def list_users(_: dict = Depends(require_role("owner"))):
=======
async def list_users(_: dict = Depends(require_role("admin"))):
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    users = await get_db().users.find({}).sort("usernameLower", 1).to_list(1000)
    return [user_out(u) for u in users]


@router.get("/invites")
<<<<<<< HEAD
async def list_invites(_: dict = Depends(require_role("owner"))):
=======
async def list_invites(_: dict = Depends(require_role("admin"))):
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    docs = await get_db().invites.find({}).sort("createdAt", -1).to_list(500)
    return [invite_out(d) for d in docs]


@router.post("/invites", status_code=201)
<<<<<<< HEAD
async def create_invite(body: InviteCreate, request: Request, actor: dict = Depends(require_role("owner"))):
    db = get_db()
    if ROLE_RANK[body.role] >= ROLE_RANK[actor["role"]] and actor["role"] != "owner":
        raise HTTPException(status_code=403, detail="You cannot invite someone to a role at or above your own")
    key = body.discord
    if await db.users.find_one({"discordLower": key}, {"_id": 1}):
        raise HTTPException(status_code=409, detail="That Discord user already has an account")
    doc = {
        "handle": body.discord,
        "handleLower": key,
        "role": "user",
        "invitedBy": str(actor["_id"]),
        "invitedByName": actor["username"],
        "createdAt": datetime.now(timezone.utc),
    }
    await db.invites.update_one({"handleLower": key}, {"$set": doc}, upsert=True)
    saved = await db.invites.find_one({"handleLower": key})
=======
async def create_invite(body: InviteCreate, request: Request, actor: dict = Depends(require_role("admin"))):
    db = get_db()
    if ROLE_RANK[body.role] >= ROLE_RANK[actor["role"]] and actor["role"] != "owner":
        raise HTTPException(status_code=403, detail="You cannot invite someone to a role at or above your own")
    key = body.email.lower()
    if await db.users.find_one({"emailLower": key, "emailVerified": {"$ne": False}}, {"_id": 1}):
        raise HTTPException(status_code=409, detail="That email already has an account. Change their role in the list instead")
    doc = {
        "email": body.email,
        "emailLower": key,
        "role": body.role,
        "invitedBy": str(actor["_id"]),
        "invitedByName": actor["username"],
        "createdAt": datetime.now(timezone.utc),
        "emailed": False,
    }
    await db.invites.update_one({"emailLower": key}, {"$set": doc}, upsert=True)
    saved = await db.invites.find_one({"emailLower": key})
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    await audit(db, str(actor["_id"]), "user.invite", meta={"role": body.role}, ip=client_ip(request))
    return invite_out(saved)


@router.delete("/invites/{invite_id}", status_code=204)
<<<<<<< HEAD
async def delete_invite(invite_id: str, request: Request, actor: dict = Depends(require_role("owner"))):
=======
async def delete_invite(invite_id: str, request: Request, actor: dict = Depends(require_role("admin"))):
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    db = get_db()
    res = await db.invites.delete_one({"_id": to_oid(invite_id)})
    if not res.deleted_count:
        raise HTTPException(status_code=404, detail="Invite not found")
    await audit(db, str(actor["_id"]), "user.invite_removed", ip=client_ip(request))


async def managed_target(db, user_id: str, actor: dict) -> dict:
    target = await db.users.find_one({"_id": to_oid(user_id)})
    if not target:
        raise HTTPException(status_code=404, detail="User not found")
    if target["role"] == "owner":
        raise HTTPException(status_code=403, detail="The owner cannot be changed here. Use Transfer ownership instead")
    if str(target["_id"]) == str(actor["_id"]):
        raise HTTPException(status_code=400, detail="You cannot change your own account here")
    if ROLE_RANK[target["role"]] >= ROLE_RANK[actor["role"]] and actor["role"] != "owner":
        raise HTTPException(status_code=403, detail="You cannot modify someone at or above your own role")
    return target


@router.patch("/users/{user_id}")
async def update_user(
    user_id: str,
    body: UserUpdate,
    request: Request,
<<<<<<< HEAD
    actor: dict = Depends(require_role("owner")),
=======
    actor: dict = Depends(require_role("admin")),
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    hub=Depends(get_hub),
):
    db = get_db()
    target = await managed_target(db, user_id, actor)
    changes = body.model_dump(exclude_unset=True)
    new_role = changes.get("role")
    if new_role and ROLE_RANK[new_role] >= ROLE_RANK[actor["role"]] and actor["role"] != "owner":
        raise HTTPException(status_code=403, detail="You cannot give someone a role at or above your own")
    if not changes:
        return user_out(target)
    await db.users.update_one({"_id": target["_id"]}, {"$set": changes})
    await hub.drop_user(user_id)
    await request.app.state.agent_hub.drop_user(user_id)
    await audit(db, str(actor["_id"]), "user.update", user_id, {"fields": list(changes)}, client_ip(request))
    return user_out(await db.users.find_one({"_id": target["_id"]}))


@router.delete("/users/{user_id}", status_code=204)
async def delete_user(
    user_id: str,
    request: Request,
<<<<<<< HEAD
    actor: dict = Depends(require_role("owner")),
=======
    actor: dict = Depends(require_role("admin")),
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    hub=Depends(get_hub),
):
    db = get_db()
    target = await managed_target(db, user_id, actor)
    await db.users.delete_one({"_id": target["_id"]})
    await hub.drop_user(user_id)
    await request.app.state.agent_hub.drop_user(user_id)
    await audit(db, str(actor["_id"]), "user.delete", user_id, {"username": target["username"]}, client_ip(request))


@router.patch("/me")
async def update_profile(body: ProfileUpdate, request: Request, user: dict = Depends(current_user)):
    db = get_db()
    changes = body.model_dump(exclude_unset=True)
    if not changes:
        return user_out(user)
    sets = {k: v for k, v in changes.items() if v is not None}
    unsets = {k: "" for k, v in changes.items() if v is None}
    update = {}
    if sets:
        update["$set"] = sets
    if unsets:
        update["$unset"] = unsets
    await db.users.update_one({"_id": user["_id"]}, update)
    await audit(db, str(user["_id"]), "user.profile", meta={"fields": list(changes)}, ip=client_ip(request))
    return user_out(await db.users.find_one({"_id": user["_id"]}))


@router.post("/transfer-ownership")
async def transfer_ownership(
    body: TransferOwnership,
    request: Request,
    actor: dict = Depends(require_role("owner")),
    hub=Depends(get_hub),
):
    db = get_db()
    await confirm_actor_password(actor, body.password)
    target = await db.users.find_one({"_id": to_oid(body.userId)})
    if not target or target.get("disabled"):
        raise HTTPException(status_code=404, detail="User not found")
    if str(target["_id"]) == str(actor["_id"]):
        raise HTTPException(status_code=400, detail="Choose someone else")
    await db.users.update_one({"_id": target["_id"]}, {"$set": {"role": "owner"}})
<<<<<<< HEAD
    await db.users.update_one({"_id": actor["_id"]}, {"$set": {"role": "user"}})
=======
    await db.users.update_one({"_id": actor["_id"]}, {"$set": {"role": "admin"}})
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    for uid in (str(target["_id"]), str(actor["_id"])):
        await hub.drop_user(uid)
        await request.app.state.agent_hub.drop_user(uid)
    await audit(db, str(actor["_id"]), "owner.transferred", str(target["_id"]), ip=client_ip(request))
    return user_out(await db.users.find_one({"_id": target["_id"]}))
