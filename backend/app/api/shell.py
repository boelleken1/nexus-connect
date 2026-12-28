from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import Field

from app.api.agent import is_local_request
from app.database import get_db
from app.middleware.auth import require_role
from app.schemas.schemas import StrictModel
from app.services import shell_bridge

router = APIRouter(prefix="/api/shell", tags=["shell"])


class AgentSettingsBody(StrictModel):
    focus_game: bool = True
    auto_paste: bool = False
    panel_hotkey: str = Field(default="", max_length=40)
    remember_panel: bool = True


class JoinRequest(StrictModel):
    url: str = Field(min_length=3, max_length=300)


def bridge_or_404():
    bridge = shell_bridge.get()
    if bridge is None:
        raise HTTPException(status_code=404, detail="Not running inside the Nexus Connect app")
    return bridge


def local_only(request: Request) -> None:
    if not is_local_request(request):
        raise HTTPException(status_code=403, detail="Updates can only be managed on the computer that runs this server")


@router.get("")
async def get_shell(_: dict = Depends(require_role("owner"))):
    return bridge_or_404().snapshot()


@router.post("/update/check")
async def check_update(request: Request, _: dict = Depends(require_role("owner"))):
    bridge = bridge_or_404()
    local_only(request)
    return bridge.check_updates()


@router.post("/update/install")
async def install_update(request: Request, _: dict = Depends(require_role("owner"))):
    bridge = bridge_or_404()
    local_only(request)
    state = bridge.install_update()
    if not state["update"]["canInstall"] and state["update"]["state"] != "installing":
        raise HTTPException(status_code=409, detail="There is no downloaded update to install")
    return state


@router.post("/join")
async def join_server(body: JoinRequest, request: Request):
    bridge = bridge_or_404()
    local_only(request)
    if await get_db().users.count_documents({}, limit=1):
        raise HTTPException(status_code=409, detail="This server already has an owner. Joining another server is only possible on a fresh install")
    try:
        ok = bridge.join_server(body.url)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if not ok:
        raise HTTPException(status_code=409, detail="This copy cannot switch servers")
    return {"restarting": True}


@router.get("/agent")
async def agent_settings(request: Request, _: dict = Depends(require_role("user"))):
    bridge = bridge_or_404()
    local_only(request)
    return {"settings": bridge.agent_settings()}


@router.put("/agent")
async def save_agent_settings(body: AgentSettingsBody, request: Request, _: dict = Depends(require_role("user"))):
    bridge = bridge_or_404()
    local_only(request)
    try:
        saved = bridge.set_agent_settings(body.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"settings": saved}


@router.post("/agent/panel-reset")
async def reset_panel(request: Request, _: dict = Depends(require_role("user"))):
    bridge = bridge_or_404()
    local_only(request)
    return {"reset": bridge.reset_panel()}


@router.get("/agent/roblox")
async def roblox_windows(request: Request, _: dict = Depends(require_role("user"))):
    bridge = bridge_or_404()
    local_only(request)
    return {"lines": bridge.roblox_lines()}
