import re
from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.constants import BroadcastType, Delivery, Role
from app.utils.commands import validate_template

CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def clean_text(value: str) -> str:
    return CONTROL_CHARS.sub("", value).strip()


def check_password(value: str) -> str:
    if len(value) < 12:
        raise ValueError("Password must be at least 12 characters")
    if len(value.encode()) > 72:
        raise ValueError("Password must be at most 72 bytes")
    return value


EMAIL_PATTERN = re.compile(r"^[^@\s]{1,64}@[^@\s]+\.[^@\s]{2,}$")


def check_email(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.strip()
    if not value:
        return None
    if len(value) > 254 or not EMAIL_PATTERN.match(value):
        raise ValueError("Enter a valid email address")
    return value


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class LoginRequest(StrictModel):
    username: str = Field(min_length=1, max_length=254)
    password: str = Field(min_length=1, max_length=128)


class SsoNonceRequest(StrictModel):
    provider: Literal["google", "apple"]


class SsoRequest(StrictModel):
    provider: Literal["google", "apple"]
    idToken: str = Field(min_length=20, max_length=8192)
    nonce: str = Field(min_length=16, max_length=128)


class DiscordStart(StrictModel):
    purpose: Literal["login", "link"] = "login"


class DiscordCallback(StrictModel):
    code: str = Field(min_length=8, max_length=512)
    state: str = Field(min_length=16, max_length=128)


class PasswordChange(StrictModel):
    currentPassword: str = Field(min_length=1, max_length=128)
    newPassword: str = Field(max_length=128)

    _check = field_validator("newPassword")(check_password)


class UserCreate(StrictModel):
    username: str = Field(pattern=r"^[A-Za-z0-9_.-]{3,32}$")
    password: str = Field(max_length=128)
    email: str | None = Field(default=None, max_length=254)
    role: Role = "viewer"
    serverIds: list[str] = Field(default_factory=list, max_length=500)

    _check = field_validator("password")(check_password)
    _email = field_validator("email")(check_email)


class UserUpdate(StrictModel):
    email: str | None = Field(default=None, max_length=254)
    role: Role | None = None
    serverIds: list[str] | None = Field(default=None, max_length=500)
    disabled: bool | None = None

    _email = field_validator("email")(check_email)


def clean_template(value: str | None) -> str | None:
    if value is None or not value.strip():
        return None
    return validate_template(value)


class ServerCreate(StrictModel):
    name: str = Field(min_length=2, max_length=64)
    ehRef: str | None = Field(default=None, max_length=128)
    maxPlayers: int = Field(default=40, ge=1, le=200)
    delivery: Delivery = "integration"
    commandTemplate: str | None = Field(default=None, max_length=300)

    @field_validator("commandTemplate")
    @classmethod
    def _template(cls, v: str | None) -> str | None:
        return clean_template(v)

    @model_validator(mode="after")
    def _agent_needs_template(self) -> "ServerCreate":
        if self.delivery == "agent" and not self.commandTemplate:
            raise ValueError("Desktop agent delivery requires a command template")
        return self

    @field_validator("name")
    @classmethod
    def _name(cls, v: str) -> str:
        v = clean_text(v)
        if len(v) < 2:
            raise ValueError("Name is too short")
        return v

    @field_validator("ehRef")
    @classmethod
    def _ref(cls, v: str | None) -> str | None:
        v = clean_text(v) if v else None
        return v or None


class ServerUpdate(StrictModel):
    name: str | None = Field(default=None, min_length=2, max_length=64)
    ehRef: str | None = Field(default=None, max_length=128)
    maxPlayers: int | None = Field(default=None, ge=1, le=200)
    delivery: Delivery | None = None
    commandTemplate: str | None = Field(default=None, max_length=300)

    @field_validator("commandTemplate")
    @classmethod
    def _template(cls, v: str | None) -> str | None:
        return clean_template(v)


class BroadcastCreate(StrictModel):
    serverId: str = Field(min_length=1, max_length=64)
    type: BroadcastType
    message: str = Field(min_length=1, max_length=500)
    scheduledFor: datetime | None = None
    mode: Literal["send", "draft"] = "send"

    @field_validator("message")
    @classmethod
    def _message(cls, v: str) -> str:
        v = clean_text(v)
        if not v:
            raise ValueError("Message cannot be empty")
        return v

    @field_validator("scheduledFor")
    @classmethod
    def _tz(cls, v: datetime | None) -> datetime | None:
        if v is not None and v.tzinfo is None:
            return v.replace(tzinfo=timezone.utc)
        return v


class NotificationPatch(StrictModel):
    toasts: bool | None = None
    failuresOnly: bool | None = None


class AppearancePatch(StrictModel):
    compact: bool | None = None
    reducedMotion: bool | None = None


class SettingsPatch(StrictModel):
    notifications: NotificationPatch | None = None
    appearance: AppearancePatch | None = None


class TestBroadcast(StrictModel):
    serverId: str = Field(min_length=1, max_length=64)
    message: str = Field(default="Nexus Connect test broadcast", min_length=1, max_length=200)


class MockToggle(StrictModel):
    enabled: bool


class MockState(StrictModel):
    online: bool | None = None
    playerCount: int | None = Field(default=None, ge=0, le=200)


class ToolBody(StrictModel):
    confirm: str | None = Field(default=None, max_length=16)


AgentFailCode = Literal[
    "no_game_window",
    "clipboard_failed",
    "focus_failed",
    "agent_shutdown",
    "agent_restarted",
    "invalid_job",
    "connection_lost",
    "internal_error",
    "other",
]


class AgentLogin(StrictModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=128)
    agentId: str = Field(pattern=r"^[A-Za-z0-9-]{8,64}$")
    hostname: str = Field(min_length=1, max_length=64)
    version: str = Field(default="unknown", max_length=32)

    @field_validator("hostname", "version")
    @classmethod
    def _clean(cls, v: str) -> str:
        return clean_text(v)


class AgentPrepared(StrictModel):
    windowFound: bool
    focused: bool
    clipboardSet: bool
    pasted: bool = False
    mode: Literal["manual", "auto_paste"] = "manual"
    windowTitle: str | None = Field(default=None, max_length=128)

    @field_validator("windowTitle")
    @classmethod
    def _title(cls, v: str | None) -> str | None:
        return clean_text(v) if v else None

    @model_validator(mode="after")
    def _consistent(self) -> "AgentPrepared":
        if not self.clipboardSet:
            raise ValueError("A prepared command must be on the clipboard; report a failure instead")
        if self.pasted and not (self.focused and self.mode == "auto_paste"):
            raise ValueError("pasted requires auto_paste mode and a focused game window")
        return self


class AgentFail(StrictModel):
    code: AgentFailCode = "other"
    detail: str = Field(default="", max_length=300)

    @field_validator("detail")
    @classmethod
    def _detail(cls, v: str) -> str:
        return clean_text(v)


class AgentCancel(StrictModel):
    reason: Literal["operator", "shutdown", "game_closed", "other"] = "operator"
