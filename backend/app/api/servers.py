from fastapi import APIRouter, Depends, HTTPException, Request

from app.database import get_db
from app.dependencies import client_ip, get_servers
from app.middleware.auth import can_access, current_user, require_role
from app.schemas.schemas import ServerCreate, ServerUpdate
from app.utils.audit import audit
from app.utils.mongo import public

router = APIRouter(prefix="/api/servers", tags=["servers"])


async def accessible(server_id: str, user: dict, svc) -> dict:
    if not can_access(user, server_id):
        raise HTTPException(status_code=404, detail="Server not found")
    return await svc.get_doc(server_id)


@router.get("")
async def list_servers(user: dict = Depends(current_user), svc=Depends(get_servers)):
    return [public(s) for s in await svc.list_for(user)]


@router.get("/{server_id}")
async def get_server(server_id: str, user: dict = Depends(current_user), svc=Depends(get_servers)):
    return public(await accessible(server_id, user, svc))


@router.post("", status_code=201)
async def create_server(body: ServerCreate, request: Request, user: dict = Depends(require_role("admin")), svc=Depends(get_servers)):
    doc = await svc.create(body, user)
    await audit(get_db(), str(user["_id"]), "server.create", str(doc["_id"]), {"name": doc["name"]}, client_ip(request))
    return public(doc)


@router.patch("/{server_id}")
async def update_server(server_id: str, body: ServerUpdate, request: Request, user: dict = Depends(require_role("admin")), svc=Depends(get_servers)):
    doc = await svc.update(server_id, body)
    await audit(get_db(), str(user["_id"]), "server.update", server_id, ip=client_ip(request))
    return public(doc)


@router.delete("/{server_id}", status_code=204)
async def delete_server(server_id: str, request: Request, user: dict = Depends(require_role("admin")), svc=Depends(get_servers)):
    await svc.delete(server_id)
    await audit(get_db(), str(user["_id"]), "server.delete", server_id, ip=client_ip(request))


@router.post("/{server_id}/connect")
async def connect_server(server_id: str, request: Request, user: dict = Depends(require_role("admin")), svc=Depends(get_servers)):
    doc = await svc.connect(server_id)
    await audit(get_db(), str(user["_id"]), "server.connect", server_id, ip=client_ip(request))
    return public(doc)


@router.post("/{server_id}/disconnect")
async def disconnect_server(server_id: str, request: Request, user: dict = Depends(require_role("admin")), svc=Depends(get_servers)):
    doc = await svc.disconnect(server_id)
    await audit(get_db(), str(user["_id"]), "server.disconnect", server_id, ip=client_ip(request))
    return public(doc)
