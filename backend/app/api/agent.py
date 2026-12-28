import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request

from app.api.auth import check_credentials, revoke, user_out
from app.config import get_settings
from app.database import get_db
from app.dependencies import client_ip, get_agents
from app.middleware.auth import agent_user, current_user, require_role
from app.models.constants import ROLE_RANK
from app.schemas.schemas import AgentCancel, AgentFail, AgentLocal, AgentLogin, AgentPairRedeem, AgentPrepared, AgentResume
from app.services.agent_service import job_out
from app.utils.audit import audit
from app.utils.mongo import to_oid
from app.utils.security import create_token

router = APIRouter(prefix="/api/agent", tags=["agent"])
web_router = APIRouter(prefix="/api/agents", tags=["agent"])


def server_time() -> datetime:
    return datetime.now(timezone.utc)


def issue(user: dict, agent_id: str):
    return create_token(str(user["_id"]), user["role"], get_settings(), scope="agent", agent_id=agent_id)


PAIR_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
PAIR_SECONDS = 600
DEVICE_DAYS = 90


def device_hash(key: str) -> str:
    return hashlib.sha256(f"{get_settings().jwt_secret}:device:{key}".encode()).hexdigest()


async def remember_device(db, user: dict, agent_id: str) -> str:
    key = secrets.token_urlsafe(32)
    await db.agentDevices.delete_many({"agentId": agent_id})
    await db.agentDevices.insert_one(
        {
            "_id": device_hash(key),
            "userId": str(user["_id"]),
            "agentId": agent_id,
            "createdAt": datetime.now(timezone.utc),
            "expiresAt": datetime.now(timezone.utc) + timedelta(days=DEVICE_DAYS),
        }
    )
    return key


def pair_key(code: str) -> str:
    clean = "".join(ch for ch in code.upper() if ch.isalnum())
    return hashlib.sha256(f"{get_settings().jwt_secret}:pair:{clean}".encode()).hexdigest()


async def start_agent_session(db, user: dict, agent_id: str, hostname: str, version: str, ip: str | None, agents, how: str, remember: bool = False) -> dict:
    if user.get("disabled"):
        raise HTTPException(status_code=403, detail="This account is disabled")
<<<<<<< HEAD
    if ROLE_RANK[user["role"]] < ROLE_RANK["user"]:
=======
    if ROLE_RANK[user["role"]] < ROLE_RANK["broadcaster"]:
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
        await audit(db, str(user["_id"]), "agent.login_denied", meta={"role": user["role"]}, ip=ip)
        raise HTTPException(status_code=403, detail="Your role cannot send broadcasts, so it cannot use the desktop agent")
    existing = await db.agents.find_one({"_id": agent_id}, {"userId": 1})
    if existing and existing["userId"] != str(user["_id"]):
        raise HTTPException(status_code=409, detail="This agent installation is registered to a different account")
    token, expires = issue(user, agent_id)
    await agents.register(user, agent_id, hostname, version)
    await audit(db, str(user["_id"]), "agent.login", agent_id[:8], {"hostname": hostname, "how": how}, ip)
    out = {
        "accessToken": token,
        "expiresAt": expires,
        "serverTime": server_time(),
        "user": user_out(user),
        "countdownSeconds": get_settings().agent_countdown_seconds,
    }
    if remember:
        out["deviceKey"] = await remember_device(db, user, agent_id)
    return out


@router.post("/pair")
<<<<<<< HEAD
async def create_pair_code(request: Request, user: dict = Depends(require_role("user"))):
=======
async def create_pair_code(request: Request, user: dict = Depends(require_role("broadcaster"))):
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    db = get_db()
    await db.agentPairs.delete_many({"userId": str(user["_id"])})
    raw = "".join(secrets.choice(PAIR_ALPHABET) for _ in range(8))
    expires = datetime.now(timezone.utc) + timedelta(seconds=PAIR_SECONDS)
    await db.agentPairs.insert_one({"_id": pair_key(raw), "userId": str(user["_id"]), "expiresAt": expires})
    await audit(db, str(user["_id"]), "agent.pair_code", ip=client_ip(request))
    return {"code": f"{raw[:4]}-{raw[4:]}", "expiresInSeconds": PAIR_SECONDS}


@router.post("/pair/redeem")
async def redeem_pair_code(body: AgentPairRedeem, request: Request, agents=Depends(get_agents)):
    db = get_db()
    ip = client_ip(request)
    stored = await db.agentPairs.find_one_and_delete({"_id": pair_key(body.code)})
    expires = stored.get("expiresAt") if stored else None
    if expires is not None and expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    if not stored or expires is None or expires < datetime.now(timezone.utc):
        await audit(db, None, "agent.pair_failed", ip=ip)
        raise HTTPException(status_code=401, detail="That pairing code is wrong or has expired. Get a new one in Nexus Connect, Settings")
    user = await db.users.find_one({"_id": to_oid(stored["userId"])})
    if not user:
        raise HTTPException(status_code=401, detail="That pairing code is wrong or has expired. Get a new one in Nexus Connect, Settings")
    return await start_agent_session(db, user, body.agentId, body.hostname, body.version, ip, agents, "pairing", body.remember)


LOCAL_HOSTS = {"127.0.0.1", "::1", "localhost"}


def is_local_request(request: Request) -> bool:
    peer = request.client.host if request.client else ""
    if peer not in ("127.0.0.1", "::1"):
        return False
    if request.headers.get("x-forwarded-for") or request.headers.get("forwarded") or request.headers.get("x-real-ip"):
        return False
    host = (request.headers.get("host") or "").rsplit(":", 1)[0].strip("[]").lower()
    return host in LOCAL_HOSTS


@router.post("/local")
async def local_start(body: AgentLocal, request: Request, agents=Depends(get_agents)):
    db = get_db()
    ip = client_ip(request)
    if not is_local_request(request):
        await audit(db, None, "agent.local_refused", ip=ip)
        raise HTTPException(status_code=403, detail="Starting without a sign-in only works on the computer that runs Nexus Connect")
    owner = await db.users.find_one({"role": "owner", "disabled": {"$ne": True}})
    if not owner:
        raise HTTPException(status_code=409, detail="Finish the first-time setup in Nexus Connect first")
    return await start_agent_session(db, owner, body.agentId, body.hostname, body.version, ip, agents, "local")


@router.post("/resume")
async def resume(body: AgentResume, request: Request, agents=Depends(get_agents)):
    db = get_db()
    ip = client_ip(request)
    stored = await db.agentDevices.find_one({"_id": device_hash(body.deviceKey)})
    expires = stored.get("expiresAt") if stored else None
    if expires is not None and expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    user = await db.users.find_one({"_id": to_oid(stored["userId"])}) if stored else None
    if not stored or stored["agentId"] != body.agentId or not user or expires is None or expires < datetime.now(timezone.utc):
        await audit(db, None, "agent.resume_failed", ip=ip)
        raise HTTPException(status_code=401, detail="This computer is no longer remembered. Pair it again with a new code")
    await db.agentDevices.update_one({"_id": stored["_id"]}, {"$set": {"expiresAt": datetime.now(timezone.utc) + timedelta(days=DEVICE_DAYS)}})
    return await start_agent_session(db, user, body.agentId, body.hostname, body.version, ip, agents, "resume")


@router.post("/login")
async def login(body: AgentLogin, request: Request, agents=Depends(get_agents)):
    db = get_db()
    ip = client_ip(request)
    user = await check_credentials(db, body.username, body.password, ip, source="agent")
    return await start_agent_session(db, user, body.agentId, body.hostname, body.version, ip, agents, "password", body.remember)


@router.post("/refresh")
async def refresh(request: Request, user: dict = Depends(agent_user)):
    db = get_db()
    token, expires = issue(user, user["_aid"])
    await revoke(db, user)
    await audit(db, str(user["_id"]), "agent.token_refreshed", user["_aid"][:8], ip=client_ip(request))
    return {"accessToken": token, "expiresAt": expires, "serverTime": server_time()}


@router.post("/logout", status_code=204)
async def logout(request: Request, forget: bool = False, user: dict = Depends(agent_user), agents=Depends(get_agents)):
    db = get_db()
    await revoke(db, user)
    if forget:
        await db.agentDevices.delete_many({"agentId": user["_aid"]})
    await agents.agent_hub.drop_user(str(user["_id"]))
    await agents.set_connected(str(user["_id"]), user["_aid"], False)
    await audit(db, str(user["_id"]), "agent.logout", user["_aid"][:8], ip=client_ip(request))


@router.get("/jobs")
async def list_jobs(user: dict = Depends(agent_user), agents=Depends(get_agents)):
    await agents.touch(str(user["_id"]), user["_aid"])
    jobs = await agents.list_active(user)
    return {"serverTime": server_time(), "jobs": [job_out(j) for j in jobs]}


@router.post("/jobs/{job_id}/claim")
async def claim(job_id: str, user: dict = Depends(agent_user), agents=Depends(get_agents)):
    agent = await get_db().agents.find_one({"_id": user["_aid"]}, {"hostname": 1})
    job = await agents.claim(job_id, user, user["_aid"], (agent or {}).get("hostname") or "agent")
    return {"serverTime": server_time(), "job": job_out(job)}


@router.post("/jobs/{job_id}/countdown")
async def countdown(job_id: str, user: dict = Depends(agent_user), agents=Depends(get_agents)):
    job = await agents.start_countdown(job_id, user, user["_aid"])
    return {"serverTime": server_time(), "job": job_out(job)}


@router.post("/jobs/{job_id}/prepare")
async def prepare(job_id: str, user: dict = Depends(agent_user), agents=Depends(get_agents)):
    job = await agents.prepare(job_id, user, user["_aid"])
    return {"serverTime": server_time(), "job": job_out(job)}


@router.post("/jobs/{job_id}/prepared")
async def prepared(job_id: str, body: AgentPrepared, user: dict = Depends(agent_user), agents=Depends(get_agents)):
    job = await agents.prepared(job_id, user, user["_aid"], body)
    return {"serverTime": server_time(), "job": job_out(job)}


@router.post("/jobs/{job_id}/confirm")
async def confirm(job_id: str, user: dict = Depends(agent_user), agents=Depends(get_agents)):
    job = await agents.confirm(job_id, user, user["_aid"])
    return {"serverTime": server_time(), "job": job_out(job)}


@router.post("/jobs/{job_id}/cancel")
async def cancel(job_id: str, body: AgentCancel, user: dict = Depends(agent_user), agents=Depends(get_agents)):
    job = await agents.cancel_by_agent(job_id, user, user["_aid"], body.reason)
    return {"serverTime": server_time(), "job": job_out(job)}


@router.post("/jobs/{job_id}/fail")
async def fail(job_id: str, body: AgentFail, user: dict = Depends(agent_user), agents=Depends(get_agents)):
    job = await agents.fail(job_id, user, user["_aid"], body.code, body.detail)
    return {"serverTime": server_time(), "job": job_out(job)}


@web_router.get("/status")
async def agent_status(user: dict = Depends(current_user), agents=Depends(get_agents)):
    return await agents.status_for(str(user["_id"]))
