import secrets
from urllib.parse import urlsplit

from app.config import Settings

SSO_ID = "sso"
SECRETS_ID = "secrets"
UPDATES_ID = "updates"
SETUP_ID = "setup"
COMMAND_ID = "command"
ACCESS_ID = "access"
MAX_ID_LENGTH = 200
DEFAULT_COMMAND = "message broadcast @all {message}"


class ConfigError(ValueError):
    pass


async def ensure_secret(db, settings: Settings) -> None:
    if settings.jwt_secret:
        return
    existing = await db.appConfig.find_one({"_id": SECRETS_ID})
    if not existing:
        await db.appConfig.update_one(
            {"_id": SECRETS_ID},
            {"$setOnInsert": {"jwtSecret": secrets.token_urlsafe(48)}},
            upsert=True,
        )
        existing = await db.appConfig.find_one({"_id": SECRETS_ID})
    settings.jwt_secret = existing["jwtSecret"]


async def get_sso(db, settings: Settings) -> dict:
    doc = await db.appConfig.find_one({"_id": SSO_ID}) or {}
    return {
        "googleClientId": doc.get("googleClientId") or settings.google_client_id,
        "googleClientSecret": doc.get("googleClientSecret"),
        "googleRedirectUri": doc.get("googleRedirectUri"),
        "discordClientId": doc.get("discordClientId"),
        "discordClientSecret": doc.get("discordClientSecret"),
        "discordRedirectUri": doc.get("discordRedirectUri"),
        "allowSignup": bool(doc["allowSignup"]) if "allowSignup" in doc else settings.sso_allow_signup,
    }


def clean_id(value: str | None, label: str) -> str | None:
    if value is None:
        return None
    text = "".join(ch for ch in value if ch.isprintable()).strip()
    if not text:
        return None
    if len(text) > MAX_ID_LENGTH or any(ch.isspace() for ch in text):
        raise ConfigError(f"{label} is not valid")
    return text


def clean_redirect(value: str | None, label: str = "Redirect URL") -> str | None:
    text = clean_id(value, label)
    if text is None:
        return None
    parts = urlsplit(text)
    local = parts.hostname in ("localhost", "127.0.0.1")
    if parts.scheme != "https" and not (parts.scheme == "http" and local):
        raise ConfigError(f"The {label} must start with https://")
    if not parts.hostname or parts.username or parts.password or parts.fragment:
        raise ConfigError(f"The {label} is not valid")
    return text


<<<<<<< HEAD
async def save_sso(db, changes: dict) -> None:
    cleaners = {
        "allowSignup": lambda v: bool(v),
        "googleClientId": lambda v: clean_id(v, "Google client ID"),
        "googleClientSecret": lambda v: clean_id(v, "Google client secret"),
        "googleRedirectUri": lambda v: clean_redirect(v, "Google redirect URL"),
        "discordClientId": lambda v: clean_id(v, "Discord client ID"),
        "discordClientSecret": lambda v: clean_id(v, "Discord client secret"),
        "discordRedirectUri": lambda v: clean_redirect(v, "Discord redirect URL"),
    }
    values = {}
    for key, value in changes.items():
        if key == "allowSignup" and value is None:
            continue
        values[key] = cleaners[key](value)
    if values:
        await db.appConfig.update_one({"_id": SSO_ID}, {"$set": values}, upsert=True)
=======
KEEP = object()


async def save_sso(
    db,
    allow_signup: bool,
    google_id: str | None = None,
    google_secret=KEEP,
    google_redirect: str | None = None,
    discord_id: str | None = None,
    discord_secret=KEEP,
    discord_redirect: str | None = None,
) -> None:
    values = {
        "allowSignup": allow_signup,
        "googleClientId": clean_id(google_id, "Google client ID"),
        "googleRedirectUri": clean_redirect(google_redirect, "Google redirect URL"),
        "discordClientId": clean_id(discord_id, "Discord client ID"),
        "discordRedirectUri": clean_redirect(discord_redirect, "Discord redirect URL"),
    }
    if google_secret is not KEEP:
        values["googleClientSecret"] = clean_id(google_secret, "Google client secret")
    if discord_secret is not KEEP:
        values["discordClientSecret"] = clean_id(discord_secret, "Discord client secret")
    await db.appConfig.update_one({"_id": SSO_ID}, {"$set": values}, upsert=True)
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d


async def get_command(db) -> str:
    doc = await db.appConfig.find_one({"_id": COMMAND_ID}) or {}
    return doc.get("template") or DEFAULT_COMMAND


async def save_command(db, template: str) -> str:
    from app.utils.commands import validate_template

    try:
        value = validate_template(template)
    except ValueError as exc:
        raise ConfigError(str(exc)) from exc
    await db.appConfig.update_one({"_id": COMMAND_ID}, {"$set": {"template": value}}, upsert=True)
    return value


async def get_app_only(db) -> bool:
    doc = await db.appConfig.find_one({"_id": ACCESS_ID}) or {}
    return bool(doc["appOnly"]) if "appOnly" in doc else True


async def save_app_only(db, value: bool) -> None:
    await db.appConfig.update_one({"_id": ACCESS_ID}, {"$set": {"appOnly": bool(value)}}, upsert=True)


async def get_update_repo(db) -> str | None:
    doc = await db.appConfig.find_one({"_id": UPDATES_ID})
    return (doc or {}).get("repo") or None


async def save_update_repo(db, repo: str | None) -> str | None:
    from app.services.updates import REPO_PATTERN

    text = (repo or "").strip()
    if text.startswith("https://github.com/"):
        text = text[len("https://github.com/"):].strip("/")
    if text.endswith(".git"):
        text = text[:-4]
    if text and not REPO_PATTERN.match(text):
        raise ConfigError("Enter the repository as owner/name, for example your-name/nexus-connect")
    await db.appConfig.update_one({"_id": UPDATES_ID}, {"$set": {"repo": text or None}}, upsert=True)
    return text or None
