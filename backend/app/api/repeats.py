from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import Field, field_validator

from app.database import get_db
from app.dependencies import client_ip
from app.middleware.auth import require_role
from app.schemas.schemas import StrictModel, clean_message
from app.utils.audit import audit

router = APIRouter(prefix="/api/repeats", tags=["repeats"])


class RepeatCreate(StrictModel):
    message: str = Field(min_length=1, max_length=400)
    intervalMinutes: int = Field(ge=1, le=1440)
    durationMinutes: int | None = Field(default=None, ge=1, le=60 * 24 * 14)

    _message = field_validator("message")(clean_message)


def service(request: Request):
    return request.app.state.repeats


@router.get("")
async def current_repeat(request: Request, user: dict = Depends(require_role("user"))):
    return await service(request).current(str(user["_id"]))


@router.post("", status_code=201)
async def start_repeat(body: RepeatCreate, request: Request, user: dict = Depends(require_role("user"))):
    created = await service(request).start(user, body.message, body.intervalMinutes, body.durationMinutes)
    await audit(get_db(), str(user["_id"]), "repeat.start", created["id"], ip=client_ip(request))
    return created


@router.delete("")
async def stop_repeat(request: Request, user: dict = Depends(require_role("user"))):
    stopped = await service(request).stop(str(user["_id"]))
    if stopped is None:
        raise HTTPException(status_code=404, detail="No repeat is running")
    await audit(get_db(), str(user["_id"]), "repeat.stop", stopped["id"], ip=client_ip(request))
    return stopped
