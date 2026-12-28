import time
import uuid

from app.middleware.security import limiter
from tests.helpers import OWNER_PASSWORD, USER_PASSWORD, admin, bearer, make_user, user_headers

DEFAULT = "message broadcast @all {message}"


from contextlib import contextmanager


@contextmanager
def agent_socket(client, token):
    with client.websocket_connect("/ws/agent") as ws:
        ws.send_json({"type": "auth", "token": token})
        assert ws.receive_json()["type"] == "ready"
        yield ws


def agent_login(client, username="devuser", password=OWNER_PASSWORD):
    limiter.clear()
    r = client.post(
        "/api/agent/login",
        json={"username": username, "password": password, "agentId": str(uuid.uuid4()), "hostname": "pc-1", "version": "1"},
    )
    assert r.status_code == 200, r.text
    return r.json()["accessToken"]


def test_default_command_is_the_documented_template(client):
    h = admin(client)
    body = client.get("/api/command", headers=h).json()
    assert body["template"] == DEFAULT
    assert body["example"] == "message broadcast @all Example message"


def test_owner_can_change_and_validate_the_command(client):
    h = admin(client)
    ok = client.put("/api/admin/command", headers=h, json={"template": "message broadcast @all {message}"})
    assert ok.status_code == 200
    assert client.put("/api/admin/command", headers=h, json={"template": "no placeholder here"}).status_code == 422
    assert client.put("/api/admin/command", headers=h, json={"template": "bad {type} {message}"}).status_code == 422
    assert client.put("/api/admin/command", headers=h, json={"template": "x\ny {message}"}).status_code == 422


def test_broadcast_needs_an_online_agent_and_never_claims_delivery(client):
    h = admin(client)
    r = client.post("/api/broadcasts", headers=h, json={"message": "Hello there"})
    assert r.status_code == 409
    assert "desktop agent" in r.json()["detail"]
    assert client.get("/api/broadcasts", headers=h).json() == []


<<<<<<< HEAD
def test_a_user_can_broadcast_but_signed_out_people_cannot(client):
    h = admin(client)
    make_user(client, h)
    assert client.post("/api/broadcasts", json={"message": "hi"}).status_code == 401
    assert client.post("/api/broadcasts", headers=user_headers(client), json={"message": "hi"}).status_code == 409
=======
def test_viewers_cannot_broadcast(client):
    h = admin(client)
    make_user(client, h)
    viewer = user_headers(client)
    assert client.post("/api/broadcasts", headers=viewer, json={"message": "hi"}).status_code == 403
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d


def test_message_validation(client):
    h = admin(client)
    assert client.post("/api/broadcasts", headers=h, json={"message": ""}).status_code == 422
    assert client.post("/api/broadcasts", headers=h, json={"message": "a" * 401}).status_code == 422
    assert client.post("/api/broadcasts", headers=h, json={"message": "line1\nline2"}).status_code == 422
    assert client.post("/api/broadcasts", headers=h, json={"message": "x", "type": "emergency"}).status_code == 422


def test_full_run_ends_in_sent_only_after_the_agent_confirms(client):
    h = admin(client)
    token = agent_login(client)
    agent = bearer(token)
    with agent_socket(client, token) as ws:
        created = client.post("/api/broadcasts", headers=h, json={"message": "Server restart in 5 minutes"})
        assert created.status_code == 201, created.text
        broadcast = created.json()
        assert broadcast["status"] == "pending"
        jobs = client.get("/api/agent/jobs", headers=agent).json()["jobs"]
        assert len(jobs) == 1
        job = jobs[0]
        assert job["command"] == "message broadcast @all Server restart in 5 minutes"
        assert "serverId" not in job
        jid = job["id"]
        assert client.post(f"/api/agent/jobs/{jid}/claim", headers=agent).status_code == 200
        assert client.post(f"/api/agent/jobs/{jid}/countdown", headers=agent).status_code == 200
        during = client.get(f"/api/broadcasts/{broadcast['id']}", headers=h).json()
        assert during["status"] != "sent"
        time.sleep(2.2)
        assert client.post(f"/api/agent/jobs/{jid}/prepare", headers=agent).status_code == 200
        done = client.post(
            f"/api/agent/jobs/{jid}/prepared",
            headers=agent,
            json={"windowFound": True, "focused": True, "clipboardSet": True, "mode": "manual"},
        )
        assert done.status_code == 200, done.text
        mid = client.get(f"/api/broadcasts/{broadcast['id']}", headers=h).json()
        assert mid["status"] == "prepared"
        confirmed = client.post(f"/api/agent/jobs/{jid}/confirm", headers=agent)
        assert confirmed.status_code == 200, confirmed.text
        final = client.get(f"/api/broadcasts/{broadcast['id']}", headers=h).json()
        assert final["status"] == "sent"
        assert final["sentAt"] is not None


def test_cancel_and_run_again(client):
    h = admin(client)
    token = agent_login(client)
    agent = bearer(token)
    with agent_socket(client, token) as ws:
        broadcast = client.post("/api/broadcasts", headers=h, json={"message": "Hello"}).json()
        jid = client.get("/api/agent/jobs", headers=agent).json()["jobs"][0]["id"]
        client.post(f"/api/agent/jobs/{jid}/claim", headers=agent)
        cancelled = client.post(f"/api/agent/jobs/{jid}/cancel", headers=agent, json={"reason": "operator"})
        assert cancelled.status_code == 200
        state = client.get(f"/api/broadcasts/{broadcast['id']}", headers=h).json()
        assert state["status"] == "cancelled"
        again = client.post(f"/api/broadcasts/{broadcast['id']}/run", headers=h)
        assert again.status_code == 200, again.text
        assert len(client.get("/api/agent/jobs", headers=agent).json()["jobs"]) == 1


def test_changing_the_command_blocks_a_stale_job(client):
    h = admin(client)
    token = agent_login(client)
    agent = bearer(token)
    with agent_socket(client, token) as ws:
        client.post("/api/broadcasts", headers=h, json={"message": "Hello"})
        jid = client.get("/api/agent/jobs", headers=agent).json()["jobs"][0]["id"]
        client.put("/api/admin/command", headers=h, json={"template": "changed {message}"})
        r = client.post(f"/api/agent/jobs/{jid}/claim", headers=agent)
        assert r.status_code in (409, 422, 403)


def test_presets_are_shared_and_protected(client):
    h = admin(client)
<<<<<<< HEAD
    make_user(client, h, "alice", "user", "alice@example.com")
    make_user(client, h, "bob", "user", "bob@example.com", password="bob-long-password-x")
=======
    make_user(client, h, "alice", "broadcaster", "alice@example.com")
    make_user(client, h, "bob", "broadcaster", "bob@example.com", password="bob-long-password-x")
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    alice = user_headers(client, "alice")
    bob = user_headers(client, "bob", "bob-long-password-x")
    made = client.post("/api/presets", headers=alice, json={"title": "Rules", "message": "Please follow the rules"})
    assert made.status_code == 201
    pid = made.json()["id"]
    assert [p["title"] for p in client.get("/api/presets", headers=bob).json()] == ["Rules"]
    assert client.delete(f"/api/presets/{pid}", headers=bob).status_code == 403
    assert client.delete(f"/api/presets/{pid}", headers=h).status_code == 204
    assert client.post("/api/presets", headers=alice, json={"title": "x", "message": "a\nb"}).status_code == 422


def test_history_lists_and_filters(client):
    h = admin(client)
    token = agent_login(client)
    with agent_socket(client, token) as ws:
        client.post("/api/broadcasts", headers=h, json={"message": "Alpha one"})
    page = client.get("/api/history", headers=h, params={"q": "alpha"}).json()
    assert page["total"] == 1 and page["items"][0]["message"] == "Alpha one"
    assert client.get("/api/history", headers=h, params={"q": "zzz"}).json()["total"] == 0


def test_servers_are_gone(client):
    h = admin(client)
    assert client.get("/api/servers", headers=h).status_code == 404
    assert client.get("/api/health/eh").status_code == 404
<<<<<<< HEAD


def test_emoji_messages_render_into_the_command():
    from app.utils.commands import render_command

    out = render_command(DEFAULT, "Server restart 🚨 in 5 minutes 🎄👨‍👩‍👧")
    assert out == "message broadcast @all Server restart 🚨 in 5 minutes 🎄👨‍👩‍👧"
=======
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
