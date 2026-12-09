import base64
import json
from urllib.parse import urlencode

import httpx

from app.utils.oidc import Identity

AUTHORIZE_URL = "https://login.microsoftonline.com/common/oauth2/v2.0/authorize"
TOKEN_URL = "https://login.microsoftonline.com/common/oauth2/v2.0/token"
GRAPH_ME = "https://graph.microsoft.com/v1.0/me"
SCOPE = "openid profile email User.Read"
PERSONAL_TENANT = "9188040d-6c67-4c5b-b112-36a304b66dad"


class MicrosoftError(Exception):
    pass


def authorize_url(client_id: str, redirect_uri: str, state: str) -> str:
    query = urlencode(
        {
            "client_id": client_id,
            "response_type": "code",
            "redirect_uri": redirect_uri,
            "response_mode": "query",
            "scope": SCOPE,
            "state": state,
            "prompt": "select_account",
        }
    )
    return f"{AUTHORIZE_URL}?{query}"


async def exchange_code(code: str, client_id: str, client_secret: str, redirect_uri: str) -> dict:
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(
                TOKEN_URL,
                data={
                    "client_id": client_id,
                    "client_secret": client_secret,
                    "grant_type": "authorization_code",
                    "code": code,
                    "redirect_uri": redirect_uri,
                    "scope": SCOPE,
                },
                headers={"Accept": "application/json"},
            )
    except httpx.HTTPError as exc:
        raise MicrosoftError("Could not reach Microsoft") from exc
    if response.status_code != 200:
        raise MicrosoftError("Microsoft refused the sign-in. Try again")
    data = response.json()
    if not isinstance(data.get("access_token"), str) or not isinstance(data.get("id_token"), str):
        raise MicrosoftError("Microsoft refused the sign-in. Try again")
    return data


def id_token_claims(token: str) -> dict:
    try:
        payload = token.split(".")[1]
        payload += "=" * (-len(payload) % 4)
        claims = json.loads(base64.urlsafe_b64decode(payload))
    except (IndexError, ValueError):
        raise MicrosoftError("Microsoft returned an unexpected response") from None
    if not isinstance(claims, dict):
        raise MicrosoftError("Microsoft returned an unexpected response")
    return claims


async def fetch_mail(access_token: str) -> str | None:
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(GRAPH_ME, headers={"Authorization": f"Bearer {access_token}"})
    except httpx.HTTPError:
        return None
    if response.status_code != 200:
        return None
    data = response.json()
    value = data.get("mail") or data.get("userPrincipalName")
    return value if isinstance(value, str) and "@" in value else None


async def fetch_identity(code: str, client_id: str, client_secret: str, redirect_uri: str) -> Identity:
    tokens = await exchange_code(code, client_id, client_secret, redirect_uri)
    claims = id_token_claims(tokens["id_token"])
    subject = claims.get("sub")
    if not isinstance(subject, str) or not subject:
        raise MicrosoftError("Microsoft returned an unexpected response")
    email = claims.get("email")
    if not (isinstance(email, str) and "@" in email):
        email = await fetch_mail(tokens["access_token"])
    personal = claims.get("tid") == PERSONAL_TENANT
    return Identity(
        provider="microsoft",
        subject=subject,
        email=email,
        email_verified=bool(personal and email),
        nonce=None,
        name=claims.get("name") if isinstance(claims.get("name"), str) else None,
    )
