import re
import time

import httpx

REPO_PATTERN = re.compile(r"^[A-Za-z0-9_.-]{1,39}/[A-Za-z0-9_.-]{1,100}$")
<<<<<<< HEAD
=======
SETUP_ASSET = "NexusConnectSetup.exe"
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
SUCCESS_TTL = 3600
FAILURE_TTL = 300
NOTES_LIMIT = 800

_cache: dict[str, tuple[float, dict]] = {}


def clear_cache() -> None:
    _cache.clear()


def parse_version(text: str | None) -> tuple[int, ...] | None:
    if not text:
        return None
    match = re.match(r"^\s*v?(\d+(?:\.\d+){0,3})(?:[-+].*)?$", text)
    if not match:
        return None
    parts = [int(p) for p in match.group(1).split(".")]
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts)


def is_newer(latest: str | None, current: str | None) -> bool:
    a, b = parse_version(latest), parse_version(current)
    return a is not None and b is not None and a > b


def safe_url(url: object) -> str | None:
    if isinstance(url, str) and url.startswith("https://github.com/"):
        return url
    return None


def summarize(release: dict, current: str) -> dict:
    tag = release.get("tag_name")
    latest = tag.lstrip("vV") if isinstance(tag, str) else None
    download = None
    for asset in release.get("assets") or []:
<<<<<<< HEAD
        if isinstance(asset, dict) and str(asset.get("name", "")).endswith("Setup.exe"):
=======
        if isinstance(asset, dict) and asset.get("name") == SETUP_ASSET:
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
            download = safe_url(asset.get("browser_download_url"))
            break
    page = safe_url(release.get("html_url"))
    notes = release.get("body")
    return {
        "current": current,
        "latest": latest,
        "available": is_newer(latest, current),
        "name": release.get("name") if isinstance(release.get("name"), str) else None,
        "downloadUrl": download or page,
        "pageUrl": page,
        "notes": notes[:NOTES_LIMIT] if isinstance(notes, str) else None,
        "publishedAt": release.get("published_at") if isinstance(release.get("published_at"), str) else None,
        "error": None,
    }


def empty(current: str, error: str | None = None) -> dict:
    return {
        "current": current,
        "latest": None,
        "available": False,
        "name": None,
        "downloadUrl": None,
        "pageUrl": None,
        "notes": None,
        "publishedAt": None,
        "error": error,
    }


async def fetch_release(repo: str) -> dict:
    async with httpx.AsyncClient(timeout=8.0, follow_redirects=False) as client:
        response = await client.get(
            f"https://api.github.com/repos/{repo}/releases/latest",
            headers={"Accept": "application/vnd.github+json", "User-Agent": "NexusConnect-update-check"},
        )
    if response.status_code == 404:
        raise LookupError("No published release was found for that repository")
    if response.status_code != 200:
        raise LookupError("GitHub did not answer the update check. Try again later")
    return response.json()


async def check(repo: str | None, current: str, force: bool = False) -> dict:
    if not repo:
        return empty(current)
    now = time.time()
    cached = _cache.get(repo)
    if cached and not force and cached[0] > now:
        return {**cached[1], "current": current, "available": is_newer(cached[1].get("latest"), current)}
    try:
        result = summarize(await fetch_release(repo), current)
        _cache[repo] = (now + SUCCESS_TTL, result)
    except (httpx.HTTPError, LookupError, ValueError) as exc:
        message = str(exc) if isinstance(exc, LookupError) else "Could not reach GitHub to check for updates"
        result = empty(current, message)
        _cache[repo] = (now + FAILURE_TTL, result)
    return result
