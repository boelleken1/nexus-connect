import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.constants import Role
from app.utils.commands import validate_single_line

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


class RegisterRequest(StrictModel):
    username: str = Field(pattern=r"^[A-Za-z0-9_.-]{3,32}$")
    email: str = Field(max_length=254)
    password: str = Field(max_length=128)

    _password = field_validator("password")(check_password)

    @field_validator("email")
    @classmethod
    def _email(cls, v: str) -> str:
        checked = check_email(v)
        if not checked:
            raise ValueError("Enter a valid email address")
        return checked


class VerifyRequest(StrictModel):
    email: str = Field(max_length=254)
    code: str = Field(pattern=r"^[0-9]{6}$")


class ResendRequest(StrictModel):
    email: str = Field(max_length=254)


class SsoNonceRequest(StrictModel):
    provider: Literal["google"]


class SsoRequest(StrictModel):
    provider: Literal["google"]
    idToken: str = Field(min_length=20, max_length=8192)
    nonce: str = Field(min_length=16, max_length=128)


class OAuthStart(StrictModel):
    purpose: Literal["login", "link"] = "login"


class OAuthCallback(StrictModel):
    code: str = Field(min_length=8, max_length=2048)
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
    confirmPassword: str | None = Field(default=None, max_length=128)

    _check = field_validator("password")(check_password)
    _email = field_validator("email")(check_email)


class UserUpdate(StrictModel):
    email: str | None = Field(default=None, max_length=254)
    role: Role | None = None
    disabled: bool | None = None
    confirmPassword: str | None = Field(default=None, max_length=128)

    _email = field_validator("email")(check_email)


class TransferOwnership(StrictModel):
    userId: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=128)


def clean_message(value: str) -> str:
    value = clean_text(value)
    if not value:
        raise ValueError("Message cannot be empty")
    return validate_single_line(value)


class BroadcastCreate(StrictModel):
    message: str = Field(min_length=1, max_length=400)

    _message = field_validator("message")(clean_message)


class PresetCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(min_length=1, max_length=60)
    message: str = Field(min_length=1, max_length=400)

    @field_validator("title")
    @classmethod
    def _title(cls, v: str) -> str:
        v = clean_text(v)
        if not v:
            raise ValueError("Give it a short name")
        return v

    _message = field_validator("message")(clean_message)


class NotificationPatch(StrictModel):
    toasts: bool | None = None
    failuresOnly: bool | None = None


class AppearancePatch(StrictModel):
    compact: bool | None = None
    reducedMotion: bool | None = None


class SettingsPatch(StrictModel):
    notifications: NotificationPatch | None = None
    appearance: AppearancePatch | None = None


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
