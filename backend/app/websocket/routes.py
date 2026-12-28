import asyncio
import time
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect

from app.config import get_settings
from app.middleware.auth import authenticate_token, ensure_app_access
from app.models.constants import ROLE_RANK
from app.websocket.agent_manager import AgentClient
from app.websocket.manager import Client

router = APIRouter()


@router.websocket("/ws")
async def ws_endpoint(ws: WebSocket) -> None:
    settings = get_settings()
    origin = ws.headers.get("origin")
    if origin and origin.rstrip("/") not in settings.cors_list:
        await ws.close(code=4403)
        return
    await ws.accept()
    try:
        first = await asyncio.wait_for(ws.receive_json(), timeout=5)
        if not isinstance(first, dict) or first.get("type") != "auth" or not isinstance(first.get("token"), str):
            raise ValueError("bad auth message")
        user = await authenticate_token(first["token"])
    except (asyncio.TimeoutError, WebSocketDisconnect, HTTPException, ValueError, RuntimeError):
        await ws.close(code=4401)
        return

    if user["_scope"] != "user":
        await ws.close(code=4401)
        return
    try:
        await ensure_app_access(ws.headers, user, ws.query_params.get("app"))
    except HTTPException:
        await ws.close(code=4403)
        return
    hub = ws.app.state.hub
    client = Client(ws=ws, user_id=str(user["_id"]), exp=float(user["_exp"]))
    hub.add(client)
    try:
        await ws.send_json({"type": "ready"})
        while True:
            msg = await ws.receive_json()
            if time.time() > client.exp:
                await ws.close(code=4401)
                return
            if isinstance(msg, dict) and msg.get("type") == "ping":
                await ws.send_json({"type": "pong"})
    except (WebSocketDisconnect, ValueError, RuntimeError):
        pass
    finally:
        hub.remove(client)


<<<<<<< HEAD
async def handle_agent_egg(app, user_id: str, egg: object) -> None:
    from app.database import get_db
    from app.services import achievements as svc

    db = get_db()
    if egg == "ghost":
        event = await svc.unlock(db, user_id, "ghost_in_the_machine")
    elif egg == "beyond":
        event = await svc.add_progress(db, user_id, "beyond.agent")
    else:
        return
    if event:
        await app.state.hub.send_to_user(user_id, {"type": "achievement.unlocked", "data": event})


=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
@router.websocket("/ws/agent")
async def ws_agent(ws: WebSocket) -> None:
    await ws.accept()
    try:
        first = await asyncio.wait_for(ws.receive_json(), timeout=5)
        if not isinstance(first, dict) or first.get("type") != "auth" or not isinstance(first.get("token"), str):
            raise ValueError("bad auth message")
        user = await authenticate_token(first["token"])
<<<<<<< HEAD
        if user["_scope"] != "agent" or not user.get("_aid") or ROLE_RANK[user["role"]] < ROLE_RANK["user"]:
=======
        if user["_scope"] != "agent" or not user.get("_aid") or ROLE_RANK[user["role"]] < ROLE_RANK["broadcaster"]:
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
            raise ValueError("not an agent token")
    except (asyncio.TimeoutError, WebSocketDisconnect, HTTPException, ValueError, RuntimeError):
        await ws.close(code=4401)
        return

    agents = ws.app.state.agents
    agent_hub = ws.app.state.agent_hub
    user_id = str(user["_id"])
    agent_id = user["_aid"]
    client = AgentClient(ws=ws, user_id=user_id, agent_id=agent_id, exp=float(user["_exp"]))
    await agent_hub.add(client)
    await agents.set_connected(user_id, agent_id, True)
    last_touch = time.time()
    try:
        await ws.send_json({"type": "ready", "serverTime": datetime.now(timezone.utc).isoformat()})
        while True:
            msg = await ws.receive_json()
            if time.time() > client.exp:
                await ws.close(code=4401)
                return
            if isinstance(msg, dict) and msg.get("type") == "ping":
                await ws.send_json({"type": "pong", "serverTime": datetime.now(timezone.utc).isoformat()})
                if time.time() - last_touch > 10:
                    await agents.touch(user_id, agent_id)
                    last_touch = time.time()
<<<<<<< HEAD
            elif isinstance(msg, dict) and msg.get("type") == "egg":
                await handle_agent_egg(ws.app, user_id, msg.get("id"))
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    except (WebSocketDisconnect, ValueError, RuntimeError):
        pass
    finally:
        if agent_hub.remove(client):
            await agents.set_connected(user_id, agent_id, False)
