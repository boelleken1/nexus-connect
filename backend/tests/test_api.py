def login(client, username="devuser", password="correct-horse-battery"):
    r = client.post("/api/auth/login", json={"username": username, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['accessToken']}"}


def make_server(client, h, name="Server A", ref="srv-a"):
    r = client.post("/api/servers", json={"name": name, "ehRef": ref, "maxPlayers": 40}, headers=h)
    assert r.status_code == 201, r.text
    return r.json()


def test_health(client):
    assert client.get("/health").json()["status"] == "ok"
    assert client.get("/health/eh").json()["mode"] == "mock"


def test_auth_required_and_bad_login(client):
    assert client.get("/api/servers").status_code == 401
    r = client.post("/api/auth/login", json={"username": "devuser", "password": "wrong-password-x"})
    assert r.status_code == 401
    me = client.get("/api/auth/me", headers=login(client)).json()
    assert me["role"] == "developer"
    assert "passwordHash" not in me


def test_logout_revokes_token(client):
    h = login(client)
    assert client.post("/api/auth/logout", headers=h).status_code == 204
    assert client.get("/api/auth/me", headers=h).status_code == 401


def test_offline_broadcast_is_pending_not_sent(client):
    h = login(client)
    s = make_server(client, h)
    r = client.post("/api/broadcasts", json={"serverId": s["id"], "type": "announcement", "message": "hello"}, headers=h)
    assert r.status_code == 201
    b = r.json()
    assert b["status"] == "pending"
    assert b["sentAt"] is None
    assert "offline" in b["statusDetail"].lower()


def test_online_mock_broadcast_confirmed_and_flagged_mock(client):
    h = login(client)
    s = make_server(client, h)
    assert client.post(f"/api/servers/{s['id']}/connect", headers=h).json()["online"] is True
    r = client.post("/api/broadcasts", json={"serverId": s["id"], "type": "emergency", "message": "test"}, headers=h)
    b = r.json()
    assert b["status"] == "sent"
    assert b["deliveryMode"] == "mock"
    assert b["sentAt"] is not None


def test_pending_delivers_after_reconnect(client):
    h = login(client)
    s = make_server(client, h)
    b = client.post("/api/broadcasts", json={"serverId": s["id"], "type": "information", "message": "later"}, headers=h).json()
    assert b["status"] == "pending"
    client.post(f"/api/servers/{s['id']}/connect", headers=h)
    sent = client.post(f"/api/broadcasts/{b['id']}/send", headers=h).json()
    assert sent["status"] == "sent"


def test_draft_and_scheduled(client):
    h = login(client)
    s = make_server(client, h)
    d = client.post("/api/broadcasts", json={"serverId": s["id"], "type": "announcement", "message": "d", "mode": "draft"}, headers=h).json()
    assert d["status"] == "draft"
    future = "2999-01-01T00:00:00Z"
    p = client.post("/api/broadcasts", json={"serverId": s["id"], "type": "announcement", "message": "p", "scheduledFor": future}, headers=h).json()
    assert p["status"] == "pending"
    assert p["statusDetail"].startswith("Scheduled")


def test_server_isolation_between_users(client):
    h = login(client)
    a = make_server(client, h, "Server A", "a")
    b = make_server(client, h, "Server B", "b")
    r = client.post("/api/auth/users", json={"username": "casey", "password": "another-long-password", "role": "broadcaster", "serverIds": [a["id"]]}, headers=h)
    assert r.status_code == 201
    hc = login(client, "casey", "another-long-password")
    assert [s["id"] for s in client.get("/api/servers", headers=hc).json()] == [a["id"]]
    assert client.get(f"/api/servers/{b['id']}", headers=hc).status_code == 404
    denied = client.post("/api/broadcasts", json={"serverId": b["id"], "type": "announcement", "message": "x"}, headers=hc)
    assert denied.status_code == 403
    client.post("/api/broadcasts", json={"serverId": b["id"], "type": "announcement", "message": "B only"}, headers=h)
    assert client.get("/api/broadcasts", headers=hc).json() == []
    assert client.get("/api/history", headers=hc).json()["total"] == 0
    assert client.get(f"/api/broadcasts?serverId={b['id']}", headers=hc).status_code == 403


def test_role_enforcement(client):
    h = login(client)
    client.post("/api/auth/users", json={"username": "viewer1", "password": "viewer-password-1", "role": "viewer"}, headers=h)
    hv = login(client, "viewer1", "viewer-password-1")
    assert client.post("/api/servers", json={"name": "Nope"}, headers=hv).status_code == 403
    assert client.get("/api/developer/status", headers=hv).status_code == 403
    assert client.get("/api/auth/users", headers=hv).status_code == 403
    s = make_server(client, h)
    r = client.post("/api/broadcasts", json={"serverId": s["id"], "type": "announcement", "message": "x"}, headers=hv)
    assert r.status_code == 403


def test_validation_rejects_bad_input(client):
    h = login(client)
    s = make_server(client, h)
    base = {"serverId": s["id"], "type": "announcement"}
    assert client.post("/api/broadcasts", json={**base, "message": ""}, headers=h).status_code == 422
    assert client.post("/api/broadcasts", json={**base, "message": "x" * 501}, headers=h).status_code == 422
    assert client.post("/api/broadcasts", json={**base, "type": "bogus", "message": "x"}, headers=h).status_code == 422
    assert client.post("/api/broadcasts", json={**base, "message": "x", "extra": 1}, headers=h).status_code == 422
    assert client.post("/api/broadcasts", json={"serverId": "not-an-id", "type": "announcement", "message": "x"}, headers=h).status_code == 404


def test_history_filters(client):
    h = login(client)
    s = make_server(client, h)
    client.post("/api/broadcasts", json={"serverId": s["id"], "type": "announcement", "message": "alpha one"}, headers=h)
    client.post("/api/broadcasts", json={"serverId": s["id"], "type": "announcement", "message": "beta two"}, headers=h)
    res = client.get("/api/history?q=alpha", headers=h).json()
    assert res["total"] == 1
    assert client.get("/api/history?status=pending", headers=h).json()["total"] == 2
    assert client.get("/api/history?status=sent", headers=h).json()["total"] == 0


def test_settings_roundtrip(client):
    h = login(client)
    assert client.get("/api/settings", headers=h).json()["notifications"]["toasts"] is True
    r = client.patch("/api/settings", json={"appearance": {"compact": True}}, headers=h).json()
    assert r["appearance"]["compact"] is True
    assert client.patch("/api/settings", json={"bogus": 1}, headers=h).status_code == 422


def test_developer_mock_controls_and_no_secrets(client):
    h = login(client)
    s = make_server(client, h)
    client.post(f"/api/servers/{s['id']}/connect", headers=h)
    st = client.post(f"/api/developer/mock/servers/{s['id']}/state", json={"playerCount": 18}, headers=h).json()
    assert st["playerCount"] == 18
    off = client.post(f"/api/developer/mock/servers/{s['id']}/state", json={"online": False}, headers=h).json()
    assert off["online"] is False
    status = client.get("/api/developer/status", headers=h)
    text = status.text
    assert "t" * 48 not in text and "mongodb://" not in text
    tb = client.post("/api/developer/test-broadcast", json={"serverId": s["id"]}, headers=h).json()
    assert tb["status"] == "pending"
    assert client.get("/api/developer/logs?category=connection", headers=h).status_code == 200


def test_real_service_never_pretends(client):
    h = login(client)
    s = make_server(client, h)
    client.post("/api/developer/mock", json={"enabled": False}, headers=h)
    assert client.get("/health/eh").json()["status"] == "unavailable"
    r = client.post(f"/api/servers/{s['id']}/connect", headers=h)
    assert r.status_code == 503
    b = client.post("/api/broadcasts", json={"serverId": s["id"], "type": "announcement", "message": "x"}, headers=h).json()
    assert b["status"] == "pending"
    assert b["sentAt"] is None


def test_websocket_auth_and_isolation(client):
    h = login(client)
    a = make_server(client, h, "Server A", "a")
    b = make_server(client, h, "Server B", "b")
    client.post("/api/auth/users", json={"username": "casey", "password": "another-long-password", "role": "viewer", "serverIds": [a["id"]]}, headers=h)
    tok_c = login(client, "casey", "another-long-password")["Authorization"].split()[1]
    with client.websocket_connect("/ws", headers={"origin": "http://localhost:5173"}) as ws:
        ws.send_json({"type": "auth", "token": "garbage"})
        try:
            ws.receive_json()
            closed = False
        except Exception:
            closed = True
        assert closed
    with client.websocket_connect("/ws", headers={"origin": "http://localhost:5173"}) as ws:
        ws.send_json({"type": "auth", "token": tok_c})
        assert ws.receive_json() == {"type": "ready"}
        client.post("/api/broadcasts", json={"serverId": b["id"], "type": "announcement", "message": "B secret"}, headers=h)
        client.post("/api/broadcasts", json={"serverId": a["id"], "type": "announcement", "message": "A msg"}, headers=h)
        msg = ws.receive_json()
        assert msg["type"] == "broadcast.created"
        assert msg["data"]["message"] == "A msg"


def test_password_change_revokes_session(client):
    h = login(client)
    r = client.post("/api/auth/password", json={"currentPassword": "correct-horse-battery", "newPassword": "brand-new-password-1"}, headers=h)
    assert r.status_code == 204
    assert client.get("/api/auth/me", headers=h).status_code == 401
    login(client, "devuser", "brand-new-password-1")
    short = client.post("/api/auth/password", json={"currentPassword": "x", "newPassword": "short"}, headers=login(client, "devuser", "brand-new-password-1"))
    assert short.status_code == 422
