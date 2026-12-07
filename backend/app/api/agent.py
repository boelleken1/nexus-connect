from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request

from app.api.auth import check_credentials, revoke, user_out
from app.config import get_settings
from app.database import get_db
from app.dependencies import client_ip, get_agents
from app.middleware.auth import agent_user, current_user
from app.models.constants import ROLE_RANK
from app.schemas.schemas import AgentCancel, AgentFail, AgentLogin, AgentPrepared
from app.services.agent_service import job_out
from app.utils.audit import audit
from app.utils.security import create_token

router = APIRouter(prefix="/api/agent", tags=["agent"])
web_router = APIRouter(prefix="/api/agents", tags=["agent"])


def server_time() -> datetime:
    return datetime.now(timezone.utc)


def issue(user: dict, agent_id: str):
    return create_token(str(user["_id"]), user["role"], get_settings(), scope="agent", agent_id=agent_id)


@router.post("/login")
async def login(body: AgentLogin, request: Request, agents=Depends(get_agents)):
    db = get_db()
    ip = client_ip(request)
    user = await check_credentials(db, body.username, body.password, ip, source="agent")
    if ROLE_RANK[user["role"]] < ROLE_RANK["broadcaster"]:
        await audit(db, str(user["_id"]), "agent.login_denied", meta={"role": user["role"]}, ip=ip)
        raise HTTPException(status_code=403, detail="Your role cannot send broadcasts, so it cannot use the desktop agent")
    existing = await db.agents.find_one({"_id": body.agentId}, {"userId": 1})
    if existing and existing["userId"] != str(user["_id"]):
        raise HTTPException(status_code=409, detail="This agent installation is registered to a different account")
    token, expires = issue(user, body.agentId)
    await agents.register(user, body.agentId, body.hostname, body.version)
    await audit(db, str(user["_id"]), "agent.login", body.agentId[:8], {"hostname": body.hostname}, ip)
    return {
        "accessToken": token,
        "expiresAt": expires,
        "serverTime": server_time(),
        "user": user_out(user),
        "countdownSeconds": get_settings().agent_countdown_seconds,
    }


@router.post("/refresh")
async def refresh(request: Request, user: dict = Depends(agent_user)):
    db = get_db()
    token, expires = issue(user, user["_aid"])
    await revoke(db, user)
    await audit(db, str(user["_id"]), "agent.token_refreshed", user["_aid"][:8], ip=client_ip(request))
    return {"accessToken": token, "expiresAt": expires, "serverTime": server_time()}


@router.post("/logout", status_code=204)
async def logout(request: Request, user: dict = Depends(agent_user), agents=Depends(get_agents)):
    db = get_db()
    await revoke(db, user)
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
