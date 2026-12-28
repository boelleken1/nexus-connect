from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import Field

from app.config import get_settings
from app.database import get_db
from app.dependencies import client_ip
from app.middleware.auth import current_user, require_role
from app.schemas.schemas import StrictModel, check_email
from app.services import app_config
from app.utils.audit import audit
from app.utils.commands import render_command

router = APIRouter(tags=["admin"])


class SsoSettings(StrictModel):
<<<<<<< HEAD
    allowSignup: bool | None = None
=======
    allowSignup: bool = False
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    googleClientId: str | None = Field(default=None, max_length=200)
    googleClientSecret: str | None = Field(default=None, max_length=200)
    googleRedirectUri: str | None = Field(default=None, max_length=300)
    discordClientId: str | None = Field(default=None, max_length=200)
    discordClientSecret: str | None = Field(default=None, max_length=200)
    discordRedirectUri: str | None = Field(default=None, max_length=300)


class CommandSettings(StrictModel):
    template: str = Field(min_length=1, max_length=300)


class AccessSettings(StrictModel):
    appOnly: bool


def sso_view(sso: dict) -> dict:
    return {
        "allowSignup": sso["allowSignup"],
        "googleClientId": sso["googleClientId"],
        "googleRedirectUri": sso["googleRedirectUri"],
        "googleSecretSet": bool(sso["googleClientSecret"]),
        "discordClientId": sso["discordClientId"],
        "discordRedirectUri": sso["discordRedirectUri"],
        "discordSecretSet": bool(sso["discordClientSecret"]),
    }


@router.get("/api/admin/sso")
async def get_sso(_: dict = Depends(require_role("owner"))):
    return sso_view(await app_config.get_sso(get_db(), get_settings()))


@router.put("/api/admin/sso")
async def put_sso(body: SsoSettings, request: Request, user: dict = Depends(require_role("owner"))):
    db = get_db()
<<<<<<< HEAD
    changes = body.model_dump(exclude_unset=True)
    try:
        await app_config.save_sso(db, changes)
=======
    fields = body.model_fields_set
    try:
        await app_config.save_sso(
            db,
            body.allowSignup,
            body.googleClientId,
            body.googleClientSecret if "googleClientSecret" in fields else app_config.KEEP,
            body.googleRedirectUri,
            body.discordClientId,
            body.discordClientSecret if "discordClientSecret" in fields else app_config.KEEP,
            body.discordRedirectUri,
        )
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    except app_config.ConfigError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    await audit(db, str(user["_id"]), "settings.sso_updated", ip=client_ip(request))
    return sso_view(await app_config.get_sso(db, get_settings()))


@router.get("/api/command")
async def get_command(_: dict = Depends(current_user)):
    template = await app_config.get_command(get_db())
    return {"template": template, "example": render_command(template, "Example message")}


@router.put("/api/admin/command")
async def put_command(body: CommandSettings, request: Request, user: dict = Depends(require_role("owner"))):
    db = get_db()
    try:
        template = await app_config.save_command(db, body.template)
    except app_config.ConfigError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    await audit(db, str(user["_id"]), "settings.command_updated", ip=client_ip(request))
    return {"template": template, "example": render_command(template, "Example message")}


@router.get("/api/admin/access")
async def get_access(_: dict = Depends(require_role("owner"))):
    return {"appOnly": await app_config.get_app_only(get_db())}


@router.put("/api/admin/access")
async def put_access(body: AccessSettings, request: Request, user: dict = Depends(require_role("owner"))):
    db = get_db()
    await app_config.save_app_only(db, body.appOnly)
    await audit(db, str(user["_id"]), "settings.access_updated", meta={"appOnly": body.appOnly}, ip=client_ip(request))
    return {"appOnly": body.appOnly}
