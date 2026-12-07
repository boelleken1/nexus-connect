import time

import pytest

from app.middleware.security import limiter

PASSWORD = "correct-horse-battery"


def login(client, username="devuser", password=PASSWORD):
    r = client.post("/api/auth/login", json={"username": username, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['accessToken']}"}


def make_server(client, h, name):
    r = client.post("/api/servers", json={"name": name, "maxPlayers": 40}, headers=h)
    assert r.status_code == 201, r.text
    return r.json()["id"]


def make_user(client, h, name, role, server_ids):
    r = client.post(
        "/api/auth/users",
        json={"username": name, "password": "another-long-password", "role": role, "serverIds": server_ids},
        headers=h,
    )
    assert r.status_code == 201, r.text
    return r.json()


def wait_for(client, h, broadcast_id, status, timeout=8):
    end = time.time() + timeout
    while time.time() < end:
        r = client.get(f"/api/broadcasts/{broadcast_id}", headers=h)
        if r.json()["status"] == status:
            return r.json()
        time.sleep(0.3)
    raise AssertionError(f"broadcast never reached {status}: {r.json()}")


def test_health_exposes_no_secrets(client):
    for path in ("/health", "/health/database", "/health/eh"):
        r = client.get(path)
        assert r.status_code == 200
        body = r.text
        assert "mongodb://" not in body and "t" * 48 not in body


def test_auth_required_and_login(client):
    assert client.get("/api/servers").status_code == 401
    assert client.get("/api/broadcasts").status_code == 401
    bad = client.post("/api/auth/login", json={"username": "devuser", "password": "wrong-password-1"})
    assert bad.status_code == 401
    unknown = client.post("/api/auth/login", json={"username": "nobody", "password": "wrong-password-1"})
    assert unknown.status_code == 401 and unknown.json() == bad.json()
    h = login(client)
    me = client.get("/api/auth/me", headers=h).json()
    assert me["role"] == "developer"
    assert "passwordHash" not in me and "usernameLower" not in me


def test_logout_revokes_token(client):
    h = login(client)
    assert client.post("/api/auth/logout", headers=h).status_code == 204
    assert client.get("/api/auth/me", headers=h).status_code == 401


def test_offline_broadcast_is_never_reported_sent_then_delivers_on_reconnect(client):
    h = login(client)
    sid = make_server(client, h, "EH Private Server A")
    r = client.post("/api/broadcasts", json={"serverId": sid, "type": "announcement", "message": "hello A"}, headers=h)
    assert r.status_code == 201
    b = r.json()
    assert b["status"] == "pending"
    assert b["sentAt"] is None
    assert "offline" in b["statusDetail"].lower()

    client.post(f"/api/servers/{sid}/connect", headers=h)
    server = client.get(f"/api/servers/{sid}", headers=h).json()
    assert server["online"] is True
    done = wait_for(client, h, b["id"], "sent")
    assert done["deliveryMode"] == "mock"
    assert done["sentAt"] is not None


def test_real_integration_never_confirms_delivery(client):
    h = login(client)
    sid = make_server(client, h, "EH Real")
    assert client.post("/api/developer/mock", json={"enabled": False}, headers=h).json()["mode"] == "real"
    r = client.post(f"/api/servers/{sid}/connect", headers=h)
    assert r.status_code == 503
    b = client.post("/api/broadcasts", json={"serverId": sid, "type": "emergency", "message": "x"}, headers=h).json()
    time.sleep(3)
    after = client.get(f"/api/broadcasts/{b['id']}", headers=h).json()
    assert after["status"] == "pending"
    assert after["sentAt"] is None


def test_server_isolation_and_roles(client):
    dev = login(client)
    a = make_server(client, dev, "Server A")
    b = make_server(client, dev, "Server B")
    make_user(client, dev, "viewer_a", "viewer", [a])
    make_user(client, dev, "caster_b", "broadcaster", [b])
    viewer = login(client, "viewer_a", "another-long-password")
    caster = login(client, "caster_b", "another-long-password")

    ids = [s["id"] for s in client.get("/api/servers", headers=viewer).json()]
    assert ids == [a]
    assert client.get(f"/api/servers/{b}", headers=viewer).status_code == 404

    r = client.post("/api/broadcasts", json={"serverId": a, "type": "information", "message": "m"}, headers=viewer)
    assert r.status_code == 403
    r = client.post("/api/broadcasts", json={"serverId": a, "type": "information", "message": "m"}, headers=caster)
    assert r.status_code == 403
    r = client.post("/api/broadcasts", json={"serverId": b, "type": "information", "message": "for B"}, headers=caster)
    assert r.status_code == 201
    b_id = r.json()["id"]

    assert client.get(f"/api/broadcasts/{b_id}", headers=viewer).status_code == 404
    assert client.get("/api/broadcasts", headers=viewer).json() == []
    assert client.get(f"/api/broadcasts?serverId={b}", headers=viewer).status_code == 403
    assert client.get("/api/history", headers=viewer).json()["total"] == 0
    assert client.get("/api/history", headers=caster).json()["total"] == 1

    assert client.post("/api/servers", json={"name": "Nope"}, headers=caster).status_code == 403
    assert client.get("/api/developer/status", headers=caster).status_code == 403
    assert client.get("/api/auth/users", headers=caster).status_code == 403


def test_admin_cannot_escalate(client):
    dev = login(client)
    make_user(client, dev, "adm", "admin", [])
    adm = login(client, "adm", "another-long-password")
    r = client.post(
        "/api/auth/users",
        json={"username": "sneaky", "password": "another-long-password", "role": "developer"},
        headers=adm,
    )
    assert r.status_code == 403
    me = client.get("/api/auth/me", headers=adm).json()
    r = client.patch(f"/api/auth/users/{me['id']}", json={"role": "developer"}, headers=adm)
    assert r.status_code == 403


def test_websocket_scoping_and_auth(client):
    dev = login(client)
    a = make_server(client, dev, "WS A")
    b = make_server(client, dev, "WS B")
    make_user(client, dev, "ws_viewer", "viewer", [a])
    viewer_token = client.post("/api/auth/login", json={"username": "ws_viewer", "password": "another-long-password"}).json()["accessToken"]

    with client.websocket_connect("/ws", headers={"origin": "http://localhost:5173"}) as ws:
        ws.send_json({"type": "auth", "token": "garbage"})
        with pytest.raises(Exception):
            ws.receive_json()

    with client.websocket_connect("/ws", headers={"origin": "http://localhost:5173"}) as ws:
        ws.send_json({"type": "auth", "token": viewer_token})
        assert ws.receive_json() == {"type": "ready"}
        client.post("/api/broadcasts", json={"serverId": b, "type": "information", "message": "secret B", "mode": "draft"}, headers=dev)
        client.post("/api/broadcasts", json={"serverId": a, "type": "information", "message": "visible A", "mode": "draft"}, headers=dev)
        seen = []
        for _ in range(3):
            msg = ws.receive_json()
            seen.append(msg)
            if msg["type"] == "broadcast.created":
                break
        created = [m for m in seen if m["type"] == "broadcast.created"]
        assert created and created[0]["data"]["message"] == "visible A"
        assert all(m.get("data", {}).get("message") != "secret B" for m in seen)

    with pytest.raises(Exception):
        with client.websocket_connect("/ws", headers={"origin": "http://evil.example"}) as ws:
            ws.receive_json()


def test_validation_and_injection_inputs(client):
    h = login(client)
    sid = make_server(client, h, "Validation")
    assert client.post("/api/broadcasts", json={"serverId": sid, "type": "bogus", "message": "x"}, headers=h).status_code == 422
    assert client.post("/api/broadcasts", json={"serverId": sid, "type": "emergency", "message": "x" * 501}, headers=h).status_code == 422
    assert client.post("/api/broadcasts", json={"serverId": sid, "type": "emergency", "message": "   "}, headers=h).status_code == 422
    assert client.post("/api/broadcasts", json={"serverId": sid, "type": "emergency", "message": "x", "extra": 1}, headers=h).status_code == 422
    assert client.post("/api/broadcasts", json={"serverId": {"$ne": ""}, "type": "emergency", "message": "x"}, headers=h).status_code == 422
    assert client.get("/api/servers/not-an-id", headers=h).status_code == 404
    r = client.get("/api/history", params={"q": ".*", "pageSize": 500}, headers=h)
    assert r.status_code == 422
    assert client.get("/api/history", params={"q": ".*"}, headers=h).json()["total"] == 0


def test_settings_roundtrip(client):
    h = login(client)
    r = client.patch("/api/settings", json={"appearance": {"compact": True}}, headers=h)
    assert r.json()["appearance"]["compact"] is True
    assert client.patch("/api/settings", json={"appearance": {"evil": True}}, headers=h).status_code == 422
    assert client.get("/api/settings", headers=h).json()["appearance"]["compact"] is True


def test_login_rate_limit(client):
    limiter.clear()
    codes = [client.post("/api/auth/login", json={"username": "devuser", "password": "wrong-password-1"}).status_code for _ in range(12)]
    assert 429 in codes
    assert codes[:10].count(401) == 10


def test_security_headers_and_no_cache(client):
    h = login(client)
    r = client.get("/api/servers", headers=h)
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["cache-control"] == "no-store"


def test_password_change_invalidates_other_sessions(client):
    dev = login(client)
    make_user(client, dev, "pw_user", "viewer", [])
    first = login(client, "pw_user", "another-long-password")
    second = login(client, "pw_user", "another-long-password")
    r = client.post(
        "/api/auth/password",
        json={"currentPassword": "another-long-password", "newPassword": "a-brand-new-password"},
        headers=first,
    )
    assert r.status_code == 204
    assert client.get("/api/auth/me", headers=first).status_code == 401
    assert client.get("/api/auth/me", headers=second).status_code == 401
    assert client.post("/api/auth/login", json={"username": "pw_user", "password": "another-long-password"}).status_code == 401
    fresh = login(client, "pw_user", "a-brand-new-password")
    assert client.get("/api/auth/me", headers=fresh).status_code == 200


def test_weak_password_rejected(client):
    dev = login(client)
    r = client.post("/api/auth/users", json={"username": "weakling", "password": "short", "role": "viewer"}, headers=dev)
    assert r.status_code == 422


def test_draft_send_and_remove_flow(client):
    h = login(client)
    sid = make_server(client, h, "Drafts")
    draft = client.post("/api/broadcasts", json={"serverId": sid, "type": "maintenance", "message": "later", "mode": "draft"}, headers=h).json()
    assert draft["status"] == "draft"
    removable = client.post("/api/broadcasts", json={"serverId": sid, "type": "maintenance", "message": "drop me", "mode": "draft"}, headers=h).json()
    assert client.delete(f"/api/broadcasts/{removable['id']}", headers=h).status_code == 204
    assert client.get(f"/api/broadcasts/{removable['id']}", headers=h).status_code == 404

    sent = client.post(f"/api/broadcasts/{draft['id']}/send", headers=h).json()
    assert sent["status"] == "pending"
    client.post(f"/api/servers/{sid}/connect", headers=h)
    wait_for(client, h, draft["id"], "sent")
    assert client.delete(f"/api/broadcasts/{draft['id']}", headers=h).status_code == 409


def test_timestamps_are_serialised_as_utc(client):
    h = login(client)
    sid = make_server(client, h, "Clock")
    b = client.post("/api/broadcasts", json={"serverId": sid, "type": "information", "message": "t", "mode": "draft"}, headers=h).json()
    assert b["createdAt"].endswith("Z") or b["createdAt"].endswith("+00:00")
