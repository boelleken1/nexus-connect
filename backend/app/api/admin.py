from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import Field

from app.config import get_settings
from app.database import get_db
from app.dependencies import client_ip
from app.middleware.auth import current_user, require_role
from app.schemas.schemas import StrictModel, check_email
from app.services import app_config, mailer
from app.utils.audit import audit
from app.utils.commands import render_command

router = APIRouter(tags=["admin"])


class SsoSettings(StrictModel):
    googleClientId: str | None = Field(default=None, max_length=200)
    allowSignup: bool = False
    discordClientId: str | None = Field(default=None, max_length=200)
    discordClientSecret: str | None = Field(default=None, max_length=200)
    discordRedirectUri: str | None = Field(default=None, max_length=300)
    microsoftClientId: str | None = Field(default=None, max_length=200)
    microsoftClientSecret: str | None = Field(default=None, max_length=200)
    microsoftRedirectUri: str | None = Field(default=None, max_length=300)


class MailSettings(StrictModel):
    host: str | None = Field(default=None, max_length=200)
    port: int = Field(default=587, ge=1, le=65535)
    user: str | None = Field(default=None, max_length=200)
    password: str | None = Field(default=None, max_length=200)
    sender: str | None = Field(default=None, max_length=254)
    tls: bool = True


class MailTest(StrictModel):
    to: str = Field(max_length=254)


class CommandSettings(StrictModel):
    template: str = Field(min_length=1, max_length=300)


class AccessSettings(StrictModel):
    appOnly: bool


def sso_view(sso: dict) -> dict:
    return {
        "googleClientId": sso["googleClientId"],
        "allowSignup": sso["allowSignup"],
        "discordClientId": sso["discordClientId"],
        "discordRedirectUri": sso["discordRedirectUri"],
        "discordSecretSet": bool(sso["discordClientSecret"]),
        "microsoftClientId": sso["microsoftClientId"],
        "microsoftRedirectUri": sso["microsoftRedirectUri"],
        "microsoftSecretSet": bool(sso["microsoftClientSecret"]),
    }


def mail_view(mail: dict) -> dict:
    return {
        "host": mail["host"],
        "port": mail["port"],
        "user": mail["user"],
        "sender": mail["sender"],
        "tls": mail["tls"],
        "passwordSet": bool(mail["password"]),
        "ready": app_config.mail_ready(mail),
    }


@router.get("/api/admin/sso")
async def get_sso(_: dict = Depends(require_role("owner"))):
    return sso_view(await app_config.get_sso(get_db(), get_settings()))


@router.put("/api/admin/sso")
async def put_sso(body: SsoSettings, request: Request, user: dict = Depends(require_role("owner"))):
    db = get_db()
    fields = body.model_fields_set
    try:
        await app_config.save_sso(
            db,
            body.googleClientId,
            body.allowSignup,
            body.discordClientId,
            body.discordClientSecret if "discordClientSecret" in fields else app_config.KEEP,
            body.discordRedirectUri,
            body.microsoftClientId,
            body.microsoftClientSecret if "microsoftClientSecret" in fields else app_config.KEEP,
            body.microsoftRedirectUri,
        )
    except app_config.ConfigError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    await audit(db, str(user["_id"]), "settings.sso_updated", ip=client_ip(request))
    return sso_view(await app_config.get_sso(db, get_settings()))


@router.get("/api/admin/mail")
async def get_mail(_: dict = Depends(require_role("owner"))):
    return mail_view(await app_config.get_mail(get_db()))


@router.put("/api/admin/mail")
async def put_mail(body: MailSettings, request: Request, user: dict = Depends(require_role("owner"))):
    db = get_db()
    try:
        await app_config.save_mail(
            db,
            body.host,
            body.port,
            body.user,
            body.password if "password" in body.model_fields_set else app_config.KEEP,
            body.sender,
            body.tls,
        )
    except app_config.ConfigError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    await audit(db, str(user["_id"]), "settings.mail_updated", ip=client_ip(request))
    return mail_view(await app_config.get_mail(db))


@router.post("/api/admin/mail/test")
async def test_mail(body: MailTest, user: dict = Depends(require_role("owner"))):
    try:
        to = check_email(body.to)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if not to:
        raise HTTPException(status_code=422, detail="Enter an email address")
    mail = await app_config.get_mail(get_db())
    try:
        await mailer.send_mail(mail, to, "Nexus Connect test email", "This is a test email from Nexus Connect.")
    except mailer.MailError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return {"ok": True, "detail": "The mail server accepted the message. Check the inbox to confirm it arrived."}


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
