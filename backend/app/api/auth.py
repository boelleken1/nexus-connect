import hashlib
import re
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request

from app.config import get_settings
from app.database import get_db
from app.dependencies import client_ip, get_hub
from app.middleware.auth import current_user, ensure_app_access, in_app, require_role
from app.models.constants import ROLE_RANK
from app.schemas.schemas import (
    LoginRequest,
    OAuthCallback,
    OAuthStart,
    PasswordChange,
    RegisterRequest,
    ResendRequest,
    SsoNonceRequest,
    SsoRequest,
    TransferOwnership,
    UserCreate,
    UserUpdate,
    VerifyRequest,
)
from app.services import app_config, mailer
from app.utils import discord, microsoft, oidc
from app.utils.audit import audit
from app.utils.mongo import HIDDEN_USER_FIELDS, public, to_oid
from app.utils.security import DUMMY_HASH, create_token, hash_password, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])

OAUTH = {"discord": discord, "microsoft": microsoft}
SSO_PROVIDERS = ("google", "microsoft", "discord")
CODE_MINUTES = 15
CODE_ATTEMPTS = 5
RESEND_SECONDS = 30
HIDDEN = HIDDEN_USER_FIELDS + ("verifyCodeHash", "verifyExpires", "verifyAttempts", "verifySentAt")


def user_out(user: dict) -> dict:
    out = public(user, HIDDEN)
    out["email"] = user.get("email")
    out["providers"] = sorted({i["provider"] for i in user.get("identities", [])})
    out["hasPassword"] = user.get("hasPassword", True)
    out["emailVerified"] = user.get("emailVerified", True)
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
    if user.get("emailVerified") is False:
        raise HTTPException(status_code=403, detail="email_not_verified")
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
    return bool(sso[f"{provider}ClientId"] and sso[f"{provider}ClientSecret"] and sso[f"{provider}RedirectUri"])


@router.get("/providers")
async def providers(request: Request):
    db = get_db()
    sso = await app_config.get_sso(db, get_settings())
    mail = await app_config.get_mail(db)
    return {
        "google": {"clientId": sso["googleClientId"]} if sso["googleClientId"] else None,
        "microsoft": {"configured": True} if oauth_ready(sso, "microsoft") else None,
        "discord": {"configured": True} if oauth_ready(sso, "discord") else None,
        "signup": sso["allowSignup"],
        "emailSignup": bool(sso["allowSignup"] and app_config.mail_ready(mail)),
        "appOnly": await app_config.get_app_only(db),
        "inApp": in_app(request.headers),
    }


async def oauth_config(provider: str) -> dict:
    if provider not in OAUTH:
        raise HTTPException(status_code=404, detail="Unknown sign-in provider")
    sso = await app_config.get_sso(get_db(), get_settings())
    if not oauth_ready(sso, provider):
        raise HTTPException(status_code=404, detail=f"{provider.title()} sign-in is not set up on this server")
    return sso


@router.post("/oauth/{provider}/start")
async def oauth_start(provider: str, body: OAuthStart):
    sso = await oauth_config(provider)
    state = secrets.token_urlsafe(32)
    expires = datetime.now(timezone.utc) + timedelta(seconds=get_settings().sso_nonce_ttl_seconds)
    await get_db().ssoNonces.insert_one({"_id": state, "provider": provider, "purpose": body.purpose, "expiresAt": expires})
    url = OAUTH[provider].authorize_url(sso[f"{provider}ClientId"], sso[f"{provider}RedirectUri"], state)
    return {"url": url}


async def oauth_identity(db, provider: str, body: OAuthCallback, purpose: str, ip: str | None) -> oidc.Identity:
    sso = await oauth_config(provider)
    stored = await db.ssoNonces.find_one_and_delete({"_id": body.state, "provider": provider, "purpose": purpose})
    expires = aware(stored.get("expiresAt")) if stored else None
    module = OAUTH[provider]
    errors = (module.DiscordError,) if provider == "discord" else (module.MicrosoftError,)
    try:
        if not stored or expires is None or expires < datetime.now(timezone.utc):
            raise errors[0]("Sign-in expired. Try again")
        return await module.fetch_identity(
            body.code, sso[f"{provider}ClientId"], sso[f"{provider}ClientSecret"], sso[f"{provider}RedirectUri"]
        )
    except errors as exc:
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


@router.post("/sso/nonce")
async def sso_nonce(body: SsoNonceRequest):
    sso = await app_config.get_sso(get_db(), get_settings())
    if not sso["googleClientId"]:
        raise HTTPException(status_code=404, detail="Google sign-in is not set up on this server")
    nonce = secrets.token_urlsafe(32)
    expires = datetime.now(timezone.utc) + timedelta(seconds=get_settings().sso_nonce_ttl_seconds)
    await get_db().ssoNonces.insert_one({"_id": nonce, "provider": body.provider, "expiresAt": expires})
    return {"nonce": nonce}


async def verified_identity(db, body: SsoRequest, ip: str | None) -> oidc.Identity:
    sso = await app_config.get_sso(db, get_settings())
    client_id = sso["googleClientId"]
    if not client_id:
        raise HTTPException(status_code=404, detail="Google sign-in is not set up on this server")
    stored = await db.ssoNonces.find_one_and_delete({"_id": body.nonce, "provider": body.provider})
    expires = aware(stored.get("expiresAt")) if stored else None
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
    return await sign_in_identity(db, identity, ip, request)


async def sign_in_identity(db, identity: oidc.Identity, ip: str | None, request: Request) -> dict:
    link = {"provider": identity.provider, "sub": identity.subject}
    user = await db.users.find_one({"identities": {"$elemMatch": link}})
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
        if not (sso["allowSignup"] and identity.email and identity.email_verified):
            await audit(db, None, "auth.sso_unlinked", meta={"provider": identity.provider}, ip=ip)
            raise HTTPException(
                status_code=403,
                detail=f"No Nexus Connect account is linked to this {identity.provider.title()} account. Ask the owner to add your email address.",
            )
        taken = {u["usernameLower"] async for u in db.users.find({}, {"usernameLower": 1})}
        username = unique_username(identity.email.split("@")[0], taken)
        doc = {
            "username": username,
            "usernameLower": username.lower(),
            "email": identity.email,
            "emailLower": identity.email.lower(),
            "emailVerified": True,
            "passwordHash": await hash_password(secrets.token_urlsafe(32)),
            "hasPassword": False,
            "identities": [link],
            "role": "viewer",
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
    await ensure_app_access(request.headers, user)
    return await issue_login(db, user, ip, {"provider": identity.provider})


@router.post("/sso/link")
async def sso_link(body: SsoRequest, request: Request, user: dict = Depends(current_user)):
    db = get_db()
    ip = client_ip(request)
    identity = await verified_identity(db, body, ip)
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


def hash_code(code: str) -> str:
    return hashlib.sha256(f"{get_settings().jwt_secret}:{code}".encode()).hexdigest()


async def send_code(db, user: dict) -> None:
    mail = await app_config.get_mail(db)
    code = f"{secrets.randbelow(1000000):06d}"
    await db.users.update_one(
        {"_id": user["_id"]},
        {
            "$set": {
                "verifyCodeHash": hash_code(code),
                "verifyExpires": datetime.now(timezone.utc) + timedelta(minutes=CODE_MINUTES),
                "verifyAttempts": 0,
                "verifySentAt": datetime.now(timezone.utc),
            }
        },
    )
    body = (
        f"Your Nexus Connect confirmation code is {code}.\n\n"
        f"It expires in {CODE_MINUTES} minutes. If you did not create this account, ignore this email."
    )
    await mailer.send_mail(mail, user["email"], "Your Nexus Connect code", body)


@router.post("/register", status_code=201)
async def register(body: RegisterRequest, request: Request):
    db = get_db()
    ip = client_ip(request)
    sso = await app_config.get_sso(db, get_settings())
    mail = await app_config.get_mail(db)
    if not (sso["allowSignup"] and app_config.mail_ready(mail)):
        raise HTTPException(status_code=403, detail="Creating an account is turned off on this server")
    email_key = body.email.lower()
    name_key = body.username.lower()
    existing_email = await db.users.find_one({"emailLower": email_key})
    if existing_email and existing_email.get("emailVerified") is not False:
        raise HTTPException(status_code=409, detail="That email or username is already in use")
    existing_name = await db.users.find_one({"usernameLower": name_key})
    if existing_name and (not existing_email or existing_name["_id"] != existing_email["_id"]):
        raise HTTPException(status_code=409, detail="That email or username is already in use")
    fields = {
        "username": body.username,
        "usernameLower": name_key,
        "email": body.email,
        "emailLower": email_key,
        "emailVerified": False,
        "passwordHash": await hash_password(body.password),
        "hasPassword": True,
        "identities": [],
        "role": "viewer",
        "disabled": False,
    }
    if existing_email:
        await db.users.update_one({"_id": existing_email["_id"]}, {"$set": fields})
        user = await db.users.find_one({"_id": existing_email["_id"]})
    else:
        fields.update(createdAt=datetime.now(timezone.utc), lastLoginAt=None)
        res = await db.users.insert_one(fields)
        user = await db.users.find_one({"_id": res.inserted_id})
    try:
        await send_code(db, user)
    except mailer.MailError:
        await db.users.delete_one({"_id": user["_id"], "emailVerified": False})
        raise HTTPException(
            status_code=502,
            detail="We could not send the confirmation email. Ask the owner to check the email settings.",
        ) from None
    await audit(db, str(user["_id"]), "user.register", ip=ip)
    return {"needsVerification": True, "email": body.email}


@router.post("/verify-email")
async def verify_email(body: VerifyRequest, request: Request):
    db = get_db()
    ip = client_ip(request)
    user = await db.users.find_one({"emailLower": body.email.strip().lower(), "emailVerified": False})
    invalid = HTTPException(status_code=400, detail="That code is not right or has expired")
    if not user or not user.get("verifyCodeHash"):
        raise invalid
    expires = aware(user.get("verifyExpires"))
    if expires is None or expires < datetime.now(timezone.utc) or user.get("verifyAttempts", 0) >= CODE_ATTEMPTS:
        raise invalid
    if not secrets.compare_digest(user["verifyCodeHash"], hash_code(body.code)):
        await db.users.update_one({"_id": user["_id"]}, {"$inc": {"verifyAttempts": 1}})
        raise invalid
    await db.users.update_one(
        {"_id": user["_id"]},
        {
            "$set": {"emailVerified": True},
            "$unset": {"verifyCodeHash": "", "verifyExpires": "", "verifyAttempts": "", "verifySentAt": ""},
        },
    )
    user = await db.users.find_one({"_id": user["_id"]})
    await audit(db, str(user["_id"]), "user.email_verified", ip=ip)
    await ensure_app_access(request.headers, user)
    return await issue_login(db, user, ip)


@router.post("/resend-code", status_code=202)
async def resend_code(body: ResendRequest):
    db = get_db()
    user = await db.users.find_one({"emailLower": body.email.strip().lower(), "emailVerified": False})
    if user:
        sent = aware(user.get("verifySentAt"))
        if sent and (datetime.now(timezone.utc) - sent).total_seconds() < RESEND_SECONDS:
            raise HTTPException(status_code=429, detail="Wait a moment before asking for another code")
        try:
            await send_code(db, user)
        except mailer.MailError:
            raise HTTPException(status_code=502, detail="We could not send the email. Ask the owner to check the email settings.") from None
    return {"ok": True}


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


async def other_active_owner(db, exclude) -> bool:
    return bool(await db.users.find_one({"role": "owner", "disabled": {"$ne": True}, "_id": {"$ne": exclude}}, {"_id": 1}))


async def confirm_actor_password(actor: dict, password: str | None) -> None:
    if not password or not await verify_password(password, actor["passwordHash"]):
        raise HTTPException(status_code=403, detail="Enter your own password to confirm this change")


@router.get("/users")
async def list_users(_: dict = Depends(require_role("admin"))):
    users = await get_db().users.find({}).sort("usernameLower", 1).to_list(1000)
    return [user_out(u) for u in users]


@router.post("/users", status_code=201)
async def create_user(body: UserCreate, request: Request, actor: dict = Depends(require_role("admin"))):
    db = get_db()
    if ROLE_RANK[body.role] > ROLE_RANK[actor["role"]] or (body.role == "owner" and actor["role"] != "owner"):
        raise HTTPException(status_code=403, detail="Only an owner can create another owner")
    if body.role == "owner":
        await confirm_actor_password(actor, body.confirmPassword)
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
        "disabled": False,
        "createdAt": datetime.now(timezone.utc),
        "lastLoginAt": None,
    }
    if body.email:
        doc.update(email=body.email, emailLower=body.email.lower(), emailVerified=True)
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
    confirm = changes.pop("confirmPassword", None)
    new_role = changes.get("role")
    if new_role and (ROLE_RANK[new_role] > ROLE_RANK[actor["role"]] or (new_role == "owner" and actor["role"] != "owner")):
        raise HTTPException(status_code=403, detail="Only an owner can make someone an owner")
    is_self = str(target["_id"]) == str(actor["_id"])
    if is_self and (changes.get("disabled") or (new_role and new_role != target["role"])):
        raise HTTPException(status_code=400, detail="You cannot disable or change the role of your own account")
    touches_owner = new_role == "owner" and target["role"] != "owner"
    removes_owner = target["role"] == "owner" and (changes.get("disabled") or (new_role and new_role != "owner"))
    if touches_owner or removes_owner:
        await confirm_actor_password(actor, confirm)
    if removes_owner and not await other_active_owner(db, target["_id"]):
        raise HTTPException(status_code=409, detail="There must always be at least one active owner")
    if "email" in changes:
        email = changes.pop("email")
        if email:
            clash = await db.users.find_one({"emailLower": email.lower(), "_id": {"$ne": target["_id"]}}, {"_id": 1})
            if clash:
                raise HTTPException(status_code=409, detail="Email is already used by another user")
            changes.update(email=email, emailLower=email.lower(), emailVerified=True)
    if not changes:
        return user_out(target)
    await db.users.update_one({"_id": target["_id"]}, {"$set": changes})
    await hub.drop_user(user_id)
    await request.app.state.agent_hub.drop_user(user_id)
    await audit(db, str(actor["_id"]), "user.update", user_id, {"fields": list(changes)}, client_ip(request))
    return user_out(await db.users.find_one({"_id": target["_id"]}))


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
    await db.users.update_one({"_id": actor["_id"]}, {"$set": {"role": "admin"}})
    for uid in (str(target["_id"]), str(actor["_id"])):
        await hub.drop_user(uid)
        await request.app.state.agent_hub.drop_user(uid)
    await audit(db, str(actor["_id"]), "owner.transferred", str(target["_id"]), ip=client_ip(request))
    return user_out(await db.users.find_one({"_id": target["_id"]}))
