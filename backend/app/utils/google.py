from urllib.parse import urlencode

import httpx

from app.utils.identity import Identity, ProviderError

AUTHORIZE_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
USER_URL = "https://openidconnect.googleapis.com/v1/userinfo"
<<<<<<< HEAD
SCOPE = "openid profile"
=======
SCOPE = "openid email profile"
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d

GoogleError = ProviderError


def authorize_url(client_id: str, redirect_uri: str, state: str) -> str:
    query = urlencode(
        {
            "client_id": client_id,
            "response_type": "code",
            "redirect_uri": redirect_uri,
            "scope": SCOPE,
            "state": state,
            "prompt": "select_account",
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
                    "client_id": client_id,
                    "client_secret": client_secret,
                    "redirect_uri": redirect_uri,
                },
                headers={"Accept": "application/json"},
            )
    except httpx.HTTPError as exc:
        raise GoogleError("Could not reach Google") from exc
    if response.status_code != 200:
        raise GoogleError("Google refused the sign-in. Check the client ID, secret and redirect URL, then try again")
    token = response.json().get("access_token")
    if not isinstance(token, str) or not token:
        raise GoogleError("Google refused the sign-in. Try again")
    return token


async def fetch_user(access_token: str) -> dict:
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(USER_URL, headers={"Authorization": f"Bearer {access_token}"})
    except httpx.HTTPError as exc:
        raise GoogleError("Could not reach Google") from exc
    if response.status_code != 200:
        raise GoogleError("Google refused the sign-in. Try again")
    return response.json()


async def fetch_identity(code: str, client_id: str, client_secret: str, redirect_uri: str) -> Identity:
    token = await exchange_code(code, client_id, client_secret, redirect_uri)
    user = await fetch_user(token)
    subject = user.get("sub")
    if not isinstance(subject, str) or not subject:
        raise GoogleError("Google returned an unexpected response")
<<<<<<< HEAD
    return Identity(
        provider="google",
        subject=subject,
        email=None,
        email_verified=False,
=======
    email = user.get("email")
    return Identity(
        provider="google",
        subject=subject,
        email=email if isinstance(email, str) and email else None,
        email_verified=user.get("email_verified") is True,
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
        nonce=None,
        name=user.get("name"),
    )
