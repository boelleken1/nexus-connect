from urllib.parse import urlencode

import httpx

from app.utils.identity import Identity, ProviderError

AUTHORIZE_URL = "https://discord.com/oauth2/authorize"
TOKEN_URL = "https://discord.com/api/oauth2/token"
USER_URL = "https://discord.com/api/users/@me"
<<<<<<< HEAD
SCOPE = "identify"
=======
SCOPE = "identify email"
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d


DiscordError = ProviderError


def authorize_url(client_id: str, redirect_uri: str, state: str) -> str:
    query = urlencode(
        {
            "client_id": client_id,
            "response_type": "code",
            "redirect_uri": redirect_uri,
            "scope": SCOPE,
            "state": state,
            "prompt": "none",
        }
    )
    return f"{AUTHORIZE_URL}?{query}"


async def exchange_code(code: str, client_id: str, client_secret: str, redirect_uri: str) -> str:
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(
                TOKEN_URL,
                data={
                    "grant_type": "authorization_code",
                    "code": code,
                    "redirect_uri": redirect_uri,
                },
                auth=(client_id, client_secret),
                headers={"Accept": "application/json"},
            )
    except httpx.HTTPError as exc:
        raise DiscordError("Could not reach Discord") from exc
    if response.status_code != 200:
        raise DiscordError("Discord refused the sign-in. Try again")
    token = response.json().get("access_token")
    if not isinstance(token, str) or not token:
        raise DiscordError("Discord refused the sign-in. Try again")
    return token


async def fetch_user(access_token: str) -> dict:
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(USER_URL, headers={"Authorization": f"Bearer {access_token}"})
    except httpx.HTTPError as exc:
        raise DiscordError("Could not reach Discord") from exc
    if response.status_code != 200:
        raise DiscordError("Discord refused the sign-in. Try again")
    return response.json()


async def fetch_identity(code: str, client_id: str, client_secret: str, redirect_uri: str) -> Identity:
    token = await exchange_code(code, client_id, client_secret, redirect_uri)
    user = await fetch_user(token)
    subject = user.get("id")
    if not isinstance(subject, str) or not subject:
        raise DiscordError("Discord returned an unexpected response")
<<<<<<< HEAD
    handle = user.get("username")
    return Identity(
        provider="discord",
        subject=subject,
        email=None,
        email_verified=False,
        nonce=None,
        name=user.get("global_name") or handle,
        handle=handle.lower() if isinstance(handle, str) and handle else None,
=======
    email = user.get("email")
    return Identity(
        provider="discord",
        subject=subject,
        email=email if isinstance(email, str) and email else None,
        email_verified=user.get("verified") is True,
        nonce=None,
        name=user.get("global_name") or user.get("username"),
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    )
