import time
from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from app.config import get_settings
from app.database import get_db
from app.dependencies import client_ip, get_agent_hub, get_broadcasts, get_eh, get_hub, get_servers
from app.middleware.auth import require_role
from app.middleware.security import limiter
from app.schemas.schemas import BroadcastCreate, MockState, MockToggle, TestBroadcast, ToolBody
from app.services.eh_service import MockEHService
from app.utils.audit import audit
from app.utils.logging import ring
from app.utils.mongo import public

router = APIRouter(prefix="/api/developer", tags=["developer"])
STARTED = time.time()


@router.get("/status")
async def status(
    _: dict = Depends(require_role("developer")),
    hub=Depends(get_hub),
    eh=Depends(get_eh),
    agent_hub=Depends(get_agent_hub),
):
    settings = get_settings()
    t0 = time.perf_counter()
    try:
        await get_db().command("ping")
        mongo = {"status": "ok", "latencyMs": round((time.perf_counter() - t0) * 1000, 1)}
    except Exception:
        mongo = {"status": "error", "latencyMs": None}
    return {
        "app": {
            "name": settings.app_name,
            "version": settings.app_version,
            "build": settings.build_number,
            "environment": settings.environment,
        },
        "fastapi": {"status": "ok", "uptimeSeconds": int(time.time() - STARTED)},
        "mongodb": mongo,
        "websocket": {"status": "ok", "clients": hub.count},
        "agents": {"connected": agent_hub.count},
        "eh": eh.describe(),
    }


@router.get("/logs")
async def logs(
    category: Literal["api", "error", "connection", "reconnect", "broadcast"] = "api",
    limit: int = Query(default=100, ge=1, le=500),
    _: dict = Depends(require_role("developer")),
):
    db = get_db()
    if category in ("api", "error"):
        return {"items": ring.snapshot(category, limit)}
    if category in ("connection", "reconnect"):
        query = {"event": {"$in": ["reconnect_attempt", "reconnect_failed"]}} if category == "reconnect" else {}
        rows = await db.connections.find(query).sort("at", -1).to_list(limit)
        items = [
            {
                "ts": r["at"],
                "level": "warn" if r["event"] in ("offline", "reconnect_failed") else "info",
                "source": r["event"],
                "message": f"{r.get('serverName')}: {r['event']}" + (f" ({r['detail']})" if r.get("detail") else ""),
            }
            for r in rows
        ]
        return {"items": items}
    rows = await db.auditLogs.find({"action": {"$regex": "^broadcast\\."}}).sort("at", -1).to_list(limit)
    items = [
        {"ts": r["at"], "level": "error" if r["action"].endswith("failed") else "info", "source": r["action"], "message": f"{r['action']} {r.get('target') or ''}".strip()}
        for r in rows
    ]
    return {"items": items}


@router.post("/test-broadcast", status_code=201)
async def test_broadcast(
    body: TestBroadcast,
    request: Request,
    user: dict = Depends(require_role("developer")),
    svc=Depends(get_broadcasts),
):
    data = BroadcastCreate(serverId=body.serverId, type="information", message=f"[TEST] {body.message}")
    doc = await svc.create(user, data, is_test=True)
    await audit(get_db(), str(user["_id"]), "broadcast.test", str(doc["_id"]), ip=client_ip(request))
    return public(doc)


@router.post("/mock")
async def toggle_mock(body: MockToggle, request: Request, user: dict = Depends(require_role("developer")), eh=Depends(get_eh)):
    try:
        eh.set_mock(body.enabled)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    await audit(get_db(), str(user["_id"]), "developer.mock_toggle", meta={"enabled": body.enabled}, ip=client_ip(request))
    return eh.describe()


@router.post("/mock/servers/{server_id}/state")
async def mock_state(
    server_id: str,
    body: MockState,
    _: dict = Depends(require_role("developer")),
    eh=Depends(get_eh),
    servers=Depends(get_servers),
):
    svc = eh.service
    if not isinstance(svc, MockEHService):
        raise HTTPException(status_code=409, detail="Mock EH service is not enabled")
    server = await servers.get_doc(server_id)
    ref = servers.ref(server)
    if body.online is not None:
        svc.simulate_outage(ref, not body.online)
        if body.online:
            await svc.connect(ref, max_players=server["maxPlayers"])
    if body.playerCount is not None:
        svc.set_player_count(ref, body.playerCount)
    return public(await servers.refresh(server_id))


@router.post("/ws-test")
async def ws_test(user: dict = Depends(require_role("developer")), hub=Depends(get_hub)):
    delivered = await hub.send_to_user(str(user["_id"]), {"type": "dev.ping", "data": {"at": datetime.now(timezone.utc)}})
    return {"delivered": delivered}


@router.post("/tools/{tool}")
async def tools(
    tool: Literal["clear-cache", "reload-config", "reset-dev-data", "check-integration"],
    request: Request,
    body: ToolBody | None = None,
    user: dict = Depends(require_role("developer")),
    servers=Depends(get_servers),
    eh=Depends(get_eh),
):
    db = get_db()
    await audit(db, str(user["_id"]), f"developer.{tool}", ip=client_ip(request))
    if tool == "clear-cache":
        limiter.clear()
        return {"ok": True}
    if tool == "reload-config":
        get_settings.cache_clear()
        return {"ok": True, "environment": get_settings().environment}
    if tool == "reset-dev-data":
        if get_settings().is_production:
            raise HTTPException(status_code=403, detail="Disabled in production")
        if not body or body.confirm != "RESET":
            raise HTTPException(status_code=400, detail="Type RESET to confirm")
        removed_b = (await db.broadcasts.delete_many({})).deleted_count
        removed_c = (await db.connections.delete_many({})).deleted_count
        return {"ok": True, "broadcastsRemoved": removed_b, "connectionEventsRemoved": removed_c}
    results = []
    for s in await db.servers.find({}).to_list(500):
        st = await eh.service.get_connection_status(servers.ref(s))
        results.append({"serverId": str(s["_id"]), "name": s["name"], "state": st.state, "detail": st.detail})
    return {"mode": eh.service.mode, "servers": results}
