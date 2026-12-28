from urllib.parse import parse_qs, urlsplit

import pytest

from app.middleware.security import limiter
from app.utils import google
from tests.helpers import admin, bearer, make_user

REDIRECT = "http://127.0.0.1:8080/auth/google"


def configure(client, headers, **extra):
    body = {"allowSignup": False, "googleClientId": "g-client.apps.googleusercontent.com", "googleClientSecret": "g-secret"}
    body.update(extra)
    limiter.clear()
    r = client.put("/api/admin/sso", headers=headers, json=body)
    assert r.status_code == 200, r.text
    return r.json()


@pytest.fixture()
def fake_google(monkeypatch):
    state = {"user": {"sub": "g-1", "email": "alice@example.com", "verified": True}, "fail": False, "redirects": []}

    async def fake_identity(code, client_id, client_secret, redirect_uri):
        assert client_secret == "g-secret"
        state["redirects"].append(redirect_uri)
        if state["fail"]:
            raise google.GoogleError("Google refused the sign-in. Try again")
        user = state["user"]
        return google.Identity("google", user["sub"], user["email"], user["verified"], None, "Alice")

    monkeypatch.setattr(google, "fetch_identity", fake_identity)
    return state


def start(client, purpose="login", redirect=REDIRECT):
    limiter.clear()
    r = client.post("/api/auth/oauth/google/start", json={"purpose": purpose, "redirectUri": redirect})
    assert r.status_code == 200, r.text
    return parse_qs(urlsplit(r.json()["url"]).query)["state"][0], r.json()


def callback(client, state, path="login", headers=None):
    limiter.clear()
    return client.post(f"/api/auth/oauth/google/{path}", headers=headers, json={"code": "abcdefgh1234", "state": state})


def test_google_needs_id_and_secret(client):
    h = admin(client)
    assert client.get("/api/auth/providers").json()["google"] is None
    configure(client, h, googleClientSecret=None)
    assert client.get("/api/auth/providers").json()["google"] is None
    configure(client, h)
    assert client.get("/api/auth/providers").json()["google"] == {"configured": True}


def test_authorize_url_is_a_code_flow_with_the_browsers_redirect(client):
    configure(client, admin(client))
    _, body = start(client)
    query = parse_qs(urlsplit(body["url"]).query)
    assert body["url"].startswith("https://accounts.google.com/o/oauth2/v2/auth?")
    assert query["redirect_uri"] == [REDIRECT] and query["response_type"] == ["code"]
    assert "g-secret" not in body["url"]


def test_redirect_must_end_in_the_provider_path(client):
    configure(client, admin(client))
    limiter.clear()
    assert client.post("/api/auth/oauth/google/start", json={"redirectUri": "http://127.0.0.1:8080/other"}).status_code == 422
    limiter.clear()
    assert client.post("/api/auth/oauth/google/start", json={"redirectUri": "http://evil.example/auth/google"}).status_code == 422
    limiter.clear()
    assert client.post("/api/auth/oauth/google/start", json={}).status_code == 422


def test_saved_redirect_overrides_the_browser(client, fake_google):
    configure(client, admin(client), googleRedirectUri="https://nexus.example.com/auth/google")
    state, body = start(client)
    assert body["redirectUri"] == "https://nexus.example.com/auth/google"


def test_login_exchanges_with_the_same_redirect(client, fake_google):
    h = admin(client)
<<<<<<< HEAD
    configure(client, h, allowSignup=True)
=======
    make_user(client, h)
    configure(client, h)
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    state, _ = start(client)
    r = callback(client, state)
    assert r.status_code == 200, r.text
    assert r.json()["user"]["providers"] == ["google"]
    assert fake_google["redirects"] == [REDIRECT]
    assert callback(client, state).status_code == 401


<<<<<<< HEAD
=======
def test_unverified_google_email_is_refused(client, fake_google):
    h = admin(client)
    make_user(client, h)
    configure(client, h)
    fake_google["user"]["verified"] = False
    state, _ = start(client)
    assert callback(client, state).status_code == 403


>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
def test_google_failure_is_a_401(client, fake_google):
    configure(client, admin(client))
    fake_google["fail"] = True
    state, _ = start(client)
    assert callback(client, state).status_code == 401


def test_link_and_unlink_google(client, fake_google):
    h = admin(client)
    make_user(client, h)
    configure(client, h)
    limiter.clear()
    token = client.post("/api/auth/login", json={"username": "alice", "password": "alice-long-password"}).json()["accessToken"]
    headers = bearer(token)
    state, _ = start(client, "link")
    r = callback(client, state, "link", headers=headers)
    assert r.status_code == 200 and r.json()["providers"] == ["google"]
    limiter.clear()
    gone = client.delete("/api/auth/sso/google", headers=headers)
    assert gone.status_code == 200 and gone.json()["providers"] == []
<<<<<<< HEAD


def test_sign_in_with_discord_first_then_connect_google_and_use_either(client, fake_google, monkeypatch):
    from app.utils import discord

    async def fake_discord(code, client_id, client_secret, redirect_uri):
        return discord.Identity("discord", "d-77", None, False, None, "Yowzer", "yowzer")

    monkeypatch.setattr(discord, "fetch_identity", fake_discord)
    h = admin(client)
    configure(client, h, allowSignup=True, discordClientId="123456789012345678", discordClientSecret="d-secret", discordRedirectUri="http://127.0.0.1:8080/auth/discord")
    limiter.clear()
    dstate = parse_qs(urlsplit(client.post("/api/auth/oauth/discord/start", json={}).json()["url"]).query)["state"][0]
    limiter.clear()
    first = client.post("/api/auth/oauth/discord/login", json={"code": "abcdefgh1234", "state": dstate})
    assert first.status_code == 200, first.text
    token = first.json()["accessToken"]
    assert first.json()["user"]["providers"] == ["discord"]
    state, _ = start(client, "link")
    linked = callback(client, state, "link", headers=bearer(token))
    assert linked.status_code == 200, linked.text
    assert sorted(linked.json()["providers"]) == ["discord", "google"]
    state2, _ = start(client)
    again = callback(client, state2)
    assert again.status_code == 200
    assert again.json()["user"]["id"] == first.json()["user"]["id"]
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
