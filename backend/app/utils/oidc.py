import time
from dataclasses import dataclass

import httpx
import jwt

PROVIDERS = {
    "google": {
        "jwks": "https://www.googleapis.com/oauth2/v3/certs",
        "issuers": ("https://accounts.google.com", "accounts.google.com"),
    },
    "apple": {
        "jwks": "https://appleid.apple.com/auth/keys",
        "issuers": ("https://appleid.apple.com",),
    },
}
JWKS_TTL_SECONDS = 3600
LEEWAY_SECONDS = 30

_cache: dict[str, tuple[float, dict]] = {}


class OidcError(Exception):
    pass


@dataclass(frozen=True)
class Identity:
    provider: str
    subject: str
    email: str | None
    email_verified: bool
    nonce: str | None
    name: str | None


async def fetch_jwks(url: str) -> dict:
    async with httpx.AsyncClient(timeout=8.0) as client:
        response = await client.get(url)
        response.raise_for_status()
        return response.json()


async def _keys(provider: str, refresh: bool) -> dict:
    url = PROVIDERS[provider]["jwks"]
    cached = _cache.get(provider)
    if cached and not refresh and time.monotonic() - cached[0] < JWKS_TTL_SECONDS:
        return cached[1]
    try:
        data = await fetch_jwks(url)
    except Exception as exc:
        if cached:
            return cached[1]
        raise OidcError("Could not reach the sign-in provider") from exc
    _cache[provider] = (time.monotonic(), data)
    return data


def clear_cache() -> None:
    _cache.clear()


def _find(jwks: dict, kid: str | None) -> dict | None:
    for key in jwks.get("keys", []):
        if key.get("kid") == kid:
            return key
    return None


def _truthy(value) -> bool:
    return value is True or (isinstance(value, str) and value.lower() == "true")


async def verify_id_token(provider: str, token: str, client_id: str) -> Identity:
    if provider not in PROVIDERS:
        raise OidcError("Unknown sign-in provider")
    try:
        header = jwt.get_unverified_header(token)
    except jwt.PyJWTError as exc:
        raise OidcError("Invalid sign-in token") from exc
    if header.get("alg") != "RS256":
        raise OidcError("Invalid sign-in token")
    jwk = _find(await _keys(provider, False), header.get("kid"))
    if jwk is None:
        jwk = _find(await _keys(provider, True), header.get("kid"))
    if jwk is None:
        raise OidcError("Invalid sign-in token")
    try:
        key = jwt.PyJWK.from_dict(jwk).key
        claims = jwt.decode(
            token,
            key,
            algorithms=["RS256"],
            audience=client_id,
            leeway=LEEWAY_SECONDS,
            options={"require": ["exp", "iat", "sub", "iss", "aud"]},
        )
    except jwt.PyJWTError as exc:
        raise OidcError("Invalid or expired sign-in token") from exc
    if claims.get("iss") not in PROVIDERS[provider]["issuers"]:
        raise OidcError("Invalid sign-in token")
    return Identity(
        provider=provider,
        subject=str(claims["sub"]),
        email=(claims.get("email") or None),
        email_verified=_truthy(claims.get("email_verified")),
        nonce=claims.get("nonce"),
        name=claims.get("name"),
    )
