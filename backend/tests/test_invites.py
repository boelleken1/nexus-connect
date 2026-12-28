import pytest

from app.middleware.security import limiter
from app.utils import discord
from tests.helpers import USER_PASSWORD, admin, bearer, make_user, user_headers


<<<<<<< HEAD
def invite(client, headers, discord_name="friend", role="user"):
    limiter.clear()
    return client.post("/api/auth/invites", headers=headers, json={"discord": discord_name, "role": role})
=======
def invite(client, headers, email="friend@example.com", role="broadcaster"):
    limiter.clear()
    return client.post("/api/auth/invites", headers=headers, json={"email": email, "role": role})
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d


def test_invite_is_listed_and_can_be_removed(client):
    h = admin(client)
    r = invite(client, h)
<<<<<<< HEAD
    assert r.status_code == 201 and r.json()["discord"] == "friend"
    assert [i["discord"] for i in client.get("/api/auth/invites", headers=h).json()] == ["friend"]
=======
    assert r.status_code == 201 and r.json()["emailed"] is False
    assert [i["email"] for i in client.get("/api/auth/invites", headers=h).json()] == ["friend@example.com"]
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    limiter.clear()
    assert client.delete(f"/api/auth/invites/{r.json()['id']}", headers=h).status_code == 204
    assert client.get("/api/auth/invites", headers=h).json() == []


<<<<<<< HEAD
def test_cannot_invite_an_existing_account_or_a_bad_name(client):
    h = admin(client)
    make_user(client, h)
    from app.database import get_db

    async def mark():
        await get_db().users.update_one({"username": "alice"}, {"$set": {"discordLower": "alice"}})

    client.portal.call(mark)
    assert invite(client, h, "@Alice").status_code == 409
    assert invite(client, h, "no spaces allowed").status_code == 422
    assert "Discord username" in invite(client, h, "x").json()["detail"] or invite(client, h, "x").status_code == 422


def test_only_the_owner_can_invite_and_nobody_can_invite_an_owner(client):
    h = admin(client)
    make_user(client, h, "low", "user", "low@example.com")
    assert invite(client, user_headers(client, "low")).status_code == 403
    assert invite(client, h, role="owner").status_code == 422
=======
def test_cannot_invite_an_existing_account_or_a_bad_email(client):
    h = admin(client)
    make_user(client, h)
    assert invite(client, h, "alice@example.com").status_code == 409
    assert invite(client, h, "not-an-email").status_code == 422
    assert "valid email" in invite(client, h, "not-an-email").json()["detail"]


def test_admin_cannot_invite_above_their_role_and_viewer_cannot_invite(client):
    h = admin(client)
    make_user(client, h, "boss", "admin", "boss@example.com")
    make_user(client, h, "low", "viewer", "low@example.com")
    assert invite(client, user_headers(client, "low")).status_code == 403
    assert invite(client, user_headers(client, "boss"), role="admin").status_code == 403
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d


def test_invited_person_signs_up_with_discord_even_when_signup_is_off(client, monkeypatch):
    h = admin(client)
    limiter.clear()
    client.put("/api/admin/sso", headers=h, json={"allowSignup": False, "discordClientId": "123456789012345678", "discordClientSecret": "s"})
<<<<<<< HEAD
    invite(client, h, "friend", "user")

    async def fake_identity(code, client_id, client_secret, redirect_uri):
        return discord.Identity("discord", "d-9", None, False, None, "Friend", "friend")
=======
    invite(client, h, "friend@example.com", "broadcaster")

    async def fake_identity(code, client_id, client_secret, redirect_uri):
        return discord.Identity("discord", "d-9", "friend@example.com", True, None, "friend")
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d

    monkeypatch.setattr(discord, "fetch_identity", fake_identity)
    limiter.clear()
    state = client.post("/api/auth/oauth/discord/start", json={"redirectUri": "http://127.0.0.1:8080/auth/discord"}).json()["url"].split("state=")[1].split("&")[0]
    limiter.clear()
    r = client.post("/api/auth/oauth/discord/login", json={"code": "abcdefgh1234", "state": state})
    assert r.status_code == 200, r.text
<<<<<<< HEAD
    assert r.json()["user"]["role"] == "user"
=======
    assert r.json()["user"]["role"] == "broadcaster"
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    assert client.get("/api/auth/invites", headers=h).json() == []


def test_uninvited_discord_person_is_refused_when_signup_is_off(client, monkeypatch):
    h = admin(client)
    limiter.clear()
    client.put("/api/admin/sso", headers=h, json={"allowSignup": False, "discordClientId": "123456789012345678", "discordClientSecret": "s"})

    async def fake_identity(code, client_id, client_secret, redirect_uri):
<<<<<<< HEAD
        return discord.Identity("discord", "d-10", None, False, None, "stranger", "stranger")
=======
        return discord.Identity("discord", "d-10", "stranger@example.com", True, None, "stranger")
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d

    monkeypatch.setattr(discord, "fetch_identity", fake_identity)
    limiter.clear()
    state = client.post("/api/auth/oauth/discord/start", json={"redirectUri": "http://127.0.0.1:8080/auth/discord"}).json()["url"].split("state=")[1].split("&")[0]
    limiter.clear()
    r = client.post("/api/auth/oauth/discord/login", json={"code": "abcdefgh1234", "state": state})
    assert r.status_code == 403 and "invite" in r.json()["detail"]


def test_username_availability(client):
    h = admin(client)
    make_user(client, h)
    limiter.clear()
    free = client.get("/api/auth/username-available", params={"username": "fresh_name"}).json()
    assert free == {"valid": True, "available": True, "reason": None}
    taken = client.get("/api/auth/username-available", params={"username": "ALICE"}).json()
    assert taken["available"] is False and "already taken" in taken["reason"]
    bad = client.get("/api/auth/username-available", params={"username": "a b"}).json()
    assert bad["valid"] is False and "3 to 32" in bad["reason"]


def test_validation_errors_are_plain_language(client):
    limiter.clear()
    r = client.post("/api/setup", json={"username": "a b", "email": "nope", "password": "short"})
    assert r.status_code == 422
    detail = r.json()["detail"]
    assert "Username must be 3 to 32 characters" in detail
    assert "valid email address" in detail
    assert "at least 12 characters" in detail
    assert "pattern" not in detail.lower()


def test_email_sign_up_and_mail_settings_are_gone(client):
    h = admin(client)
    limiter.clear()
    assert client.post("/api/auth/register", json={"username": "x_y", "email": "a@b.co", "password": "a" * 12}).status_code in (404, 405)
    assert client.get("/api/admin/mail", headers=h).status_code in (404, 405)
    assert "emailSignup" not in client.get("/api/auth/providers").json()


def test_profile_name_and_picture_can_be_set_and_removed(client):
    h = admin(client)
    picture = "data:image/png;base64,iVBORw0KGgo="
    limiter.clear()
    r = client.patch("/api/auth/me", headers=h, json={"displayName": "  The Boss ", "avatar": picture})
    assert r.status_code == 200 and r.json()["displayName"] == "The Boss" and r.json()["avatar"] == picture
    limiter.clear()
    r = client.patch("/api/auth/me", headers=h, json={"avatar": None})
    assert r.json()["avatar"] is None and r.json()["displayName"] == "The Boss"
    limiter.clear()
    assert client.patch("/api/auth/me", headers=h, json={"avatar": "data:text/html;base64,AAAA"}).status_code == 422
    limiter.clear()
    assert client.patch("/api/auth/me", headers=h, json={"displayName": None}).json()["displayName"] is None


def test_installed_app_header_counts_as_the_app(client):
    h = admin(client)
    make_user(client, h)
    limiter.clear()
    other = {"user-agent": "Mozilla/5.0 Mobile Safari"}
    assert client.post("/api/auth/login", json={"username": "alice", "password": USER_PASSWORD}, headers=other).status_code == 403
    limiter.clear()
    ok = client.post("/api/auth/login", json={"username": "alice", "password": USER_PASSWORD}, headers={**other, "x-nexus-app": "pwa"})
    assert ok.status_code == 200
    assert bearer(ok.json()["accessToken"])


def test_agent_can_be_remembered_and_forgotten(client):
    h = admin(client)
<<<<<<< HEAD
    make_user(client, h, "caster", "user", "caster@example.com")
=======
    make_user(client, h, "caster", "broadcaster", "caster@example.com")
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    uh = user_headers(client, "caster")
    limiter.clear()
    code = client.post("/api/agent/pair", headers=uh).json()["code"]
    agent = {"agentId": "agent-1234-abcd", "hostname": "pc", "version": "1"}
    limiter.clear()
    paired = client.post("/api/agent/pair/redeem", json={"code": code, "remember": True, **agent})
    assert paired.status_code == 200, paired.text
    key = paired.json()["deviceKey"]
    limiter.clear()
    assert client.post("/api/agent/resume", json={"deviceKey": key, **agent}).status_code == 200
    limiter.clear()
    assert client.post("/api/agent/resume", json={"deviceKey": key, **{**agent, "agentId": "other-1234-xxxx"}}).status_code == 401
    limiter.clear()
    assert client.post("/api/agent/resume", json={"deviceKey": "x" * 43, **agent}).status_code == 401
    limiter.clear()
    token = client.post("/api/agent/resume", json={"deviceKey": key, **agent}).json()["accessToken"]
    limiter.clear()
    assert client.post("/api/agent/logout?forget=true", headers=bearer(token)).status_code == 204
    limiter.clear()
    assert client.post("/api/agent/resume", json={"deviceKey": key, **agent}).status_code == 401


<<<<<<< HEAD
def test_remembered_agent_stops_when_the_account_is_disabled(client):
    h = admin(client)
    made = make_user(client, h, "caster", "user", "caster@example.com")
=======
def test_remembered_agent_stops_when_the_role_is_lowered(client):
    h = admin(client)
    made = make_user(client, h, "caster", "broadcaster", "caster@example.com")
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    uh = user_headers(client, "caster")
    limiter.clear()
    code = client.post("/api/agent/pair", headers=uh).json()["code"]
    agent = {"agentId": "agent-5678-abcd", "hostname": "pc", "version": "1"}
    limiter.clear()
    key = client.post("/api/agent/pair/redeem", json={"code": code, "remember": True, **agent}).json()["deviceKey"]
    limiter.clear()
<<<<<<< HEAD
    assert client.patch(f"/api/auth/users/{made['id']}", headers=h, json={"disabled": True}).status_code == 200
=======
    assert client.patch(f"/api/auth/users/{made['id']}", headers=h, json={"role": "viewer"}).status_code == 200
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    limiter.clear()
    assert client.post("/api/agent/resume", json={"deviceKey": key, **agent}).status_code == 403


def test_agent_starts_on_the_server_computer_without_a_sign_in(client, monkeypatch):
    from app.api import agent as agent_api

    admin(client)
    agent = {"agentId": "agent-9999-abcd", "hostname": "pc", "version": "1"}
    limiter.clear()
    assert client.post("/api/agent/local", json=agent).status_code == 403
    monkeypatch.setattr(agent_api, "is_local_request", lambda request: True)
    limiter.clear()
    r = client.post("/api/agent/local", json=agent)
    assert r.status_code == 200, r.text
    assert r.json()["user"]["role"] == "owner" and r.json()["accessToken"]


def test_local_start_refuses_forwarded_requests():
    from starlette.requests import Request

    from app.api.agent import is_local_request

    def make(host, headers):
        scope = {"type": "http", "client": (host, 1234), "headers": [(k.encode(), v.encode()) for k, v in headers.items()], "method": "POST", "path": "/", "query_string": b""}
        return Request(scope)

    assert is_local_request(make("127.0.0.1", {"host": "127.0.0.1:8080"}))
    assert is_local_request(make("::1", {"host": "localhost:8080"}))
    assert not is_local_request(make("127.0.0.1", {"host": "127.0.0.1:8080", "x-forwarded-for": "8.8.8.8"}))
    assert not is_local_request(make("192.168.1.9", {"host": "192.168.1.5:8080"}))
    assert not is_local_request(make("127.0.0.1", {"host": "example.com"}))
