from urllib.parse import parse_qs, urlsplit

import pytest

from app.middleware.security import limiter
from app.utils import discord
from tests.helpers import admin, bearer, make_user

REDIRECT = "http://127.0.0.1:8080/auth/discord"


def configure(client, headers, **extra):
    body = {
        "googleClientId": "test-google-client",
        "allowSignup": False,
        "discordClientId": "123456789012345678",
        "discordClientSecret": "super-secret-value",
        "discordRedirectUri": REDIRECT,
    }
    body.update(extra)
    limiter.clear()
    r = client.put("/api/admin/sso", headers=headers, json=body)
    assert r.status_code == 200, r.text
    return r.json()


@pytest.fixture()
def fake_discord(monkeypatch):
    state = {"user": {"id": "d-1", "username": "alice", "email": "alice@example.com", "verified": True}, "fail": False}

    async def fake_identity(code, client_id, client_secret, redirect_uri):
        assert client_secret == "super-secret-value"
        assert redirect_uri == REDIRECT
        if state["fail"]:
            raise discord.DiscordError("Discord refused the sign-in. Try again")
        user = state["user"]
<<<<<<< HEAD
        return discord.Identity("discord", user["id"], None, False, None, user["username"], user["username"].lower())
=======
        return discord.Identity("discord", user["id"], user["email"], user["verified"], None, user["username"])
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d

    monkeypatch.setattr(discord, "fetch_identity", fake_identity)
    return state


def start(client, purpose="login"):
    limiter.clear()
    r = client.post("/api/auth/oauth/discord/start", json={"purpose": purpose})
    assert r.status_code == 200, r.text
    url = r.json()["url"]
    return parse_qs(urlsplit(url).query)["state"][0], url


def callback(client, state, path="login", headers=None, code="abcdefgh1234"):
    limiter.clear()
    return client.post(f"/api/auth/oauth/discord/{path}", headers=headers, json={"code": code, "state": state})


def test_discord_hidden_until_configured(client):
    assert client.get("/api/auth/providers").json()["discord"] is None
    limiter.clear()
    assert client.post("/api/auth/oauth/discord/start", json={}).status_code == 404


def test_settings_never_return_the_secret(client):
    view = configure(client, admin(client))
    assert view["discordSecretSet"] is True
    assert "discordClientSecret" not in view
    assert "super-secret-value" not in client.get("/api/admin/sso", headers=admin(client)).text
    assert client.get("/api/auth/providers").json()["discord"] == {"configured": True}


def test_secret_kept_when_omitted_and_cleared_when_empty(client):
    h = admin(client)
    configure(client, h)
    limiter.clear()
    body = {"allowSignup": False, "discordClientId": "123456789012345678", "discordRedirectUri": REDIRECT}
    kept = client.put("/api/admin/sso", headers=h, json=body).json()
    assert kept["discordSecretSet"] is True
    limiter.clear()
    cleared = client.put("/api/admin/sso", headers=h, json={**body, "discordClientSecret": ""}).json()
    assert cleared["discordSecretSet"] is False
    assert client.get("/api/auth/providers").json()["discord"] is None


def test_authorize_url_uses_code_flow_and_state(client):
    configure(client, admin(client))
    state, url = start(client)
    query = parse_qs(urlsplit(url).query)
    assert url.startswith("https://discord.com/oauth2/authorize?")
    assert query["client_id"] == ["123456789012345678"]
    assert query["response_type"] == ["code"]
    assert query["redirect_uri"] == [REDIRECT]
<<<<<<< HEAD
    assert query["scope"] == ["identify"]
=======
    assert query["scope"] == ["identify email"]
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    assert "client_secret" not in url
    assert len(state) >= 32


<<<<<<< HEAD
def test_discord_login_creates_then_reuses_the_account_without_any_email(client, fake_discord):
    h = admin(client)
    configure(client, h, allowSignup=True)
=======
def test_discord_login_links_by_verified_email(client, fake_discord):
    h = admin(client)
    make_user(client, h)
    configure(client, h)
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    state, _ = start(client)
    r = callback(client, state)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["user"]["username"] == "alice"
    assert body["user"]["providers"] == ["discord"]
<<<<<<< HEAD
    assert not body["user"].get("email")
    assert client.get("/api/auth/me", headers=bearer(body["accessToken"])).status_code == 200
    state2, _ = start(client)
=======
    assert client.get("/api/auth/me", headers=bearer(body["accessToken"])).status_code == 200
    state2, _ = start(client)
    fake_discord["user"]["email"] = "other@example.com"
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    again = callback(client, state2)
    assert again.status_code == 200
    assert again.json()["user"]["username"] == "alice"


def test_state_is_single_use(client, fake_discord):
    h = admin(client)
<<<<<<< HEAD
    configure(client, h, allowSignup=True)
=======
    make_user(client, h)
    configure(client, h)
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    state, _ = start(client)
    assert callback(client, state).status_code == 200
    assert callback(client, state).status_code == 401


def test_unknown_state_rejected(client, fake_discord):
    configure(client, admin(client))
    assert callback(client, "x" * 40).status_code == 401


def test_state_for_link_cannot_log_in(client, fake_discord):
    h = admin(client)
    make_user(client, h)
    configure(client, h)
    state, _ = start(client, "link")
    assert callback(client, state, "login").status_code == 401


<<<<<<< HEAD
def test_discord_does_not_take_over_an_existing_account_with_the_same_name(client, fake_discord):
    h = admin(client)
    make_user(client, h)
    configure(client, h)
=======
def test_unverified_discord_email_does_not_link(client, fake_discord):
    h = admin(client)
    make_user(client, h)
    configure(client, h)
    fake_discord["user"]["verified"] = False
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    state, _ = start(client)
    assert callback(client, state).status_code == 403


def test_unlinked_discord_user_refused_without_signup(client, fake_discord):
    h = admin(client)
    configure(client, h)
<<<<<<< HEAD
=======
    fake_discord["user"]["email"] = "nobody@example.com"
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    state, _ = start(client)
    r = callback(client, state)
    assert r.status_code == 403
    assert "closed" in r.json()["detail"]


<<<<<<< HEAD
def test_signup_creates_user_when_allowed(client, fake_discord):
    h = admin(client)
    configure(client, h, allowSignup=True)
    state, _ = start(client)
    r = callback(client, state)
    assert r.status_code == 200
    assert r.json()["user"]["role"] == "user"
=======
def test_signup_creates_viewer_when_allowed(client, fake_discord):
    h = admin(client)
    configure(client, h, allowSignup=True)
    fake_discord["user"]["email"] = "new@example.com"
    state, _ = start(client)
    r = callback(client, state)
    assert r.status_code == 200
    assert r.json()["user"]["role"] == "viewer"
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d


def test_discord_provider_failure_is_a_401(client, fake_discord):
    configure(client, admin(client))
    fake_discord["fail"] = True
    state, _ = start(client)
    assert callback(client, state).status_code == 401


def test_link_and_unlink_discord(client, fake_discord):
    h = admin(client)
    make_user(client, h)
    configure(client, h)
    login = client.post("/api/auth/login", json={"username": "alice", "password": "alice-long-password"}).json()
    headers = bearer(login["accessToken"])
    state, _ = start(client, "link")
    r = callback(client, state, "link", headers=headers)
    assert r.status_code == 200, r.text
    assert r.json()["providers"] == ["discord"]
    limiter.clear()
    gone = client.delete("/api/auth/sso/discord", headers=headers)
    assert gone.status_code == 200
    assert gone.json()["providers"] == []


def test_link_requires_sign_in(client, fake_discord):
    configure(client, admin(client))
    state, _ = start(client, "link")
    assert callback(client, state, "link").status_code == 401


def test_redirect_must_be_https_or_local(client):
    h = admin(client)
    limiter.clear()
    r = client.put(
        "/api/admin/sso",
        headers=h,
        json={"allowSignup": False, "discordClientId": "1", "discordRedirectUri": "http://evil.example/cb"},
    )
    assert r.status_code == 422


<<<<<<< HEAD
def test_discord_scope_asks_for_no_email_and_new_user_gets_an_account(client, fake_discord):
    h = admin(client)
    configure(client, h, allowSignup=True)
    fake_discord["user"].update(username="CoolPlayer")
=======
def test_new_discord_user_without_a_verified_email_still_gets_an_account(client, fake_discord):
    h = admin(client)
    configure(client, h, allowSignup=True)
    fake_discord["user"].update(email=None, verified=False, username="CoolPlayer")
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    state, _ = start(client)
    r = callback(client, state)
    assert r.status_code == 200, r.text
    user = r.json()["user"]
<<<<<<< HEAD
    assert user["role"] == "user" and user["username"].lower().startswith("coolplayer")
    assert not user.get("email")


def test_discord_asks_for_no_email_and_google_neither():
    from app.utils import google

    assert discord.SCOPE == "identify"
    assert "email" not in google.SCOPE.split()
=======
    assert user["role"] == "viewer" and user["username"].lower().startswith("coolplayer")
    assert not user.get("email")
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
