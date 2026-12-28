<<<<<<< HEAD
import unicodedata
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.constants import Role
from app.utils.commands import validate_single_line

CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def clean_text(value: str) -> str:
    return CONTROL_CHARS.sub("", value).strip()


<<<<<<< HEAD
NAME_ALLOWED_PUNCT = set(" .'_-")


def name_problem(value: str) -> str | None:
    for ch in value:
        cat = unicodedata.category(ch)
        if cat[0] in ("L", "M", "N") or ch in NAME_ALLOWED_PUNCT:
            continue
        return "Names can only contain letters, numbers, spaces and . ' _ -"
    return None


def safe_display_name(value: str) -> str:
    kept = "".join(ch for ch in value if unicodedata.category(ch)[0] in ("L", "M", "N") or ch in NAME_ALLOWED_PUNCT)
    return " ".join(kept.split())[:40].strip()


=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
def check_password(value: str) -> str:
    if len(value) < 12:
        raise ValueError("Password must be at least 12 characters")
    if len(value.encode()) > 72:
        raise ValueError("Password must be at most 72 bytes")
    return value


USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9_.-]{3,32}$")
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


class OAuthStart(StrictModel):
    purpose: Literal["login", "link"] = "login"
    redirectUri: str | None = Field(default=None, max_length=300)


class OAuthCallback(StrictModel):
    code: str = Field(min_length=8, max_length=2048)
    state: str = Field(min_length=16, max_length=128)


class PasswordChange(StrictModel):
    currentPassword: str = Field(min_length=1, max_length=128)
    newPassword: str = Field(max_length=128)

    _check = field_validator("newPassword")(check_password)


<<<<<<< HEAD
ManagedRole = Literal["user"]


class InviteCreate(StrictModel):
    discord: str = Field(min_length=2, max_length=32)
    role: ManagedRole = "user"

    @field_validator("discord")
    @classmethod
    def _discord(cls, v: str) -> str:
        cleaned = v.strip().lstrip("@").lower()
        if not re.fullmatch(r"[a-z0-9_.]{2,32}", cleaned):
            raise ValueError("Enter a Discord username with 2 to 32 letters, numbers, dots or underscores")
        return cleaned
=======
ManagedRole = Literal["viewer", "broadcaster", "admin"]


class InviteCreate(StrictModel):
    email: str = Field(max_length=254)
    role: ManagedRole = "viewer"

    @field_validator("email")
    @classmethod
    def _email(cls, v: str) -> str:
        checked = check_email(v)
        if not checked:
            raise ValueError("Enter a valid email address")
        return checked
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d


class UserUpdate(StrictModel):
    role: ManagedRole | None = None
    disabled: bool | None = None


AVATAR_PATTERN = re.compile(r"^data:image/(png|jpeg|webp);base64,[A-Za-z0-9+/=]+$")
MAX_AVATAR_CHARS = 140_000


class ProfileUpdate(StrictModel):
    displayName: str | None = Field(default=None, max_length=40)
    avatar: str | None = Field(default=None, max_length=MAX_AVATAR_CHARS)

    @field_validator("displayName")
    @classmethod
    def _name(cls, v: str | None) -> str | None:
        if v is None:
            return None
        v = clean_text(v)
<<<<<<< HEAD
        if v:
            problem = name_problem(v)
            if problem:
                raise ValueError(problem)
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
        return v or None

    @field_validator("avatar")
    @classmethod
    def _avatar(cls, v: str | None) -> str | None:
        if v is None or v == "":
            return None
        if not AVATAR_PATTERN.match(v):
            raise ValueError("The picture must be a PNG, JPEG or WebP image")
        return v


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
<<<<<<< HEAD
    skin: str | None = Field(default=None, pattern=r"^[a-z]{3,20}$")
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d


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


class AgentPairRedeem(StrictModel):
    code: str = Field(min_length=8, max_length=16)
    remember: bool = False
    agentId: str = Field(pattern=r"^[A-Za-z0-9-]{8,64}$")
    hostname: str = Field(min_length=1, max_length=64)
    version: str = Field(default="unknown", max_length=32)

    @field_validator("hostname", "version")
    @classmethod
    def _clean(cls, v: str) -> str:
        return clean_text(v)


class AgentLocal(StrictModel):
    agentId: str = Field(pattern=r"^[A-Za-z0-9-]{8,64}$")
    hostname: str = Field(min_length=1, max_length=64)
    version: str = Field(default="unknown", max_length=32)

    @field_validator("hostname", "version")
    @classmethod
    def _clean(cls, v: str) -> str:
        return clean_text(v)


class AgentResume(StrictModel):
    deviceKey: str = Field(min_length=20, max_length=128)
    agentId: str = Field(pattern=r"^[A-Za-z0-9-]{8,64}$")
    hostname: str = Field(min_length=1, max_length=64)
    version: str = Field(default="unknown", max_length=32)

    @field_validator("hostname", "version")
    @classmethod
    def _clean(cls, v: str) -> str:
        return clean_text(v)


class AgentLogin(StrictModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=128)
    remember: bool = False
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
