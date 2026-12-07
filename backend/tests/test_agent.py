import time
from datetime import datetime, timedelta, timezone

import pytest

from app.middleware.security import limiter
from app.services import agent_service

DEV_PASSWORD = "correct-horse-battery"
USER_PASSWORD = "another-long-password"
AGENT_A = "aaaaaaaa-0000-4000-8000-000000000001"
AGENT_B = "bbbbbbbb-0000-4000-8000-000000000002"
REPORT = {"windowFound": True, "focused": True, "clipboardSet": True, "pasted": False, "mode": "manual"}


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


def user_login(client, username="devuser", password=DEV_PASSWORD):
    limiter.clear()
    r = client.post("/api/auth/login", json={"username": username, "password": password})
    assert r.status_code == 200, r.text
    return bearer(r.json()["accessToken"])


def agent_login(client, username, agent_id=AGENT_A, password=USER_PASSWORD):
    limiter.clear()
    return client.post(
        "/api/agent/login",
        json={"username": username, "password": password, "agentId": agent_id, "hostname": "TESTPC", "version": "0.1.0"},
    )


def agent_headers(client, username, agent_id=AGENT_A):
    r = agent_login(client, username, agent_id)
    assert r.status_code == 200, r.text
    return bearer(r.json()["accessToken"])


def make_user(client, dev, name, role, server_ids):
    r = client.post(
        "/api/auth/users",
        json={"username": name, "password": USER_PASSWORD, "role": role, "serverIds": server_ids},
        headers=dev,
    )
    assert r.status_code == 201, r.text
    return r.json()


def make_agent_server(client, dev, name="Agent Server", template="TESTCMD {message}"):
    r = client.post("/api/servers", json={"name": name, "delivery": "agent", "commandTemplate": template}, headers=dev)
    assert r.status_code == 201, r.text
    return r.json()["id"]


def open_agent_ws(client, headers):
    token = headers["Authorization"].split()[1]
    ws = client.websocket_connect("/ws/agent")
    sock = ws.__enter__()
    sock.send_json({"type": "auth", "token": token})
    assert sock.receive_json()["type"] == "ready"
    return ws, sock


def send_broadcast(client, headers, server_id, message="hello world", **extra):
    return client.post(
        "/api/broadcasts",
        json={"serverId": server_id, "type": "announcement", "message": message, **extra},
        headers=headers,
    )


def get_broadcast(client, headers, bid):
    return client.get(f"/api/broadcasts/{bid}", headers=headers).json()


def active_job(client, agent_h):
    jobs = client.get("/api/agent/jobs", headers=agent_h).json()["jobs"]
    assert len(jobs) == 1, jobs
    return jobs[0]["id"]


@pytest.fixture()
def world(client):
    dev = user_login(client)
    server = make_agent_server(client, dev)
    make_user(client, dev, "caster", "broadcaster", [server])
    caster = user_login(client, "caster", USER_PASSWORD)
    agent = agent_headers(client, "caster")
    return {"client": client, "dev": dev, "server": server, "caster": caster, "agent": agent}


def test_scope_separation(client):
    dev = user_login(client)
    server = make_agent_server(client, dev)
    make_user(client, dev, "viewer1", "viewer", [server])
    make_user(client, dev, "caster", "broadcaster", [server])

    assert agent_login(client, "viewer1").status_code == 403
    assert agent_login(client, "caster", password="wrong-password-x").status_code == 401
    agent = agent_headers(client, "caster")
    user_h = user_login(client, "caster", USER_PASSWORD)

    assert client.get("/api/servers", headers=agent).status_code == 403
    assert client.get("/api/auth/me", headers=agent).status_code == 403
    assert client.post("/api/broadcasts", json={"serverId": server, "type": "announcement", "message": "x"}, headers=agent).status_code == 403
    assert client.get("/api/agent/jobs", headers=user_h).status_code == 403
    assert client.get("/api/agent/jobs").status_code == 401

    with pytest.raises(Exception):
        with client.websocket_connect("/ws") as ws:
            ws.send_json({"type": "auth", "token": agent["Authorization"].split()[1]})
            ws.receive_json()
    with pytest.raises(Exception):
        with client.websocket_connect("/ws/agent") as ws:
            ws.send_json({"type": "auth", "token": user_h["Authorization"].split()[1]})
            ws.receive_json()


def test_agent_registered_to_other_account_is_refused(client):
    dev = user_login(client)
    make_user(client, dev, "caster", "broadcaster", [])
    make_user(client, dev, "caster2", "broadcaster", [])
    assert agent_login(client, "caster").status_code == 200
    assert agent_login(client, "caster2").status_code == 409


def test_agent_login_is_rate_limited(client):
    limiter.clear()
    codes = [
        client.post(
            "/api/agent/login",
            json={"username": "nobody", "password": "nope-nope-nope", "agentId": AGENT_A, "hostname": "PC"},
        ).status_code
        for _ in range(12)
    ]
    assert 429 in codes


def test_server_config_validation(client):
    dev = user_login(client)
    assert client.post("/api/servers", json={"name": "No Template", "delivery": "agent"}, headers=dev).status_code == 422
    for bad in ("no placeholder", "CMD {message} {message}", "CMD {message} {evil}", "CMD {message"):
        r = client.post("/api/servers", json={"name": "Bad", "delivery": "agent", "commandTemplate": bad}, headers=dev)
        assert r.status_code == 422, bad
    plain = client.post("/api/servers", json={"name": "Plain"}, headers=dev).json()["id"]
    assert client.patch(f"/api/servers/{plain}", json={"delivery": "agent"}, headers=dev).status_code == 422
    server = make_agent_server(client, dev)
    assert client.post(f"/api/servers/{server}/connect", headers=dev).status_code == 409
    got = client.get(f"/api/servers/{server}", headers=dev).json()
    assert got["delivery"] == "agent" and got["online"] is False


def test_no_agent_connected_blocks_send_but_not_drafts(world):
    c = world["client"]
    r = send_broadcast(c, world["caster"], world["server"])
    assert r.status_code == 409
    assert "agent" in r.json()["detail"].lower()
    draft = send_broadcast(c, world["caster"], world["server"], mode="draft")
    assert draft.status_code == 201 and draft.json()["status"] == "draft"


def test_single_line_enforced(world):
    c = world["client"]
    for message in ("line one\nline two", "a b"):
        r = send_broadcast(c, world["caster"], world["server"], message=message, mode="draft")
        assert r.status_code == 422, repr(message)


def test_full_lifecycle_never_reports_sent_before_operator_confirms(world):
    c, caster, agent, server = world["client"], world["caster"], world["agent"], world["server"]
    ws_ctx, ws = open_agent_ws(c, agent)
    try:
        r = send_broadcast(c, caster, server, message="Maintenance in five minutes")
        assert r.status_code == 201
        bid = r.json()["id"]
        assert r.json()["status"] == "pending"
        pushed = ws.receive_json()
        assert pushed["type"] == "job.available"
        assert pushed["data"]["command"] == "TESTCMD Maintenance in five minutes"
        assert pushed["data"]["countdownSeconds"] == 2
        jid = pushed["data"]["id"]

        assert c.post(f"/api/agent/jobs/{jid}/claim", headers=agent).status_code == 200
        assert c.post(f"/api/agent/jobs/{jid}/claim", headers=agent).status_code == 200
        assert get_broadcast(c, caster, bid)["status"] == "pending"

        assert c.post(f"/api/agent/jobs/{jid}/prepare", headers=agent).status_code == 409
        assert c.post(f"/api/agent/jobs/{jid}/confirm", headers=agent).status_code == 409

        assert c.post(f"/api/agent/jobs/{jid}/countdown", headers=agent).status_code == 200
        first_end = c.post(f"/api/agent/jobs/{jid}/countdown", headers=agent).json()["job"]["countdownEndsAt"]
        assert get_broadcast(c, caster, bid)["status"] == "countdown"
        assert c.post(f"/api/agent/jobs/{jid}/prepare", headers=agent).status_code == 409
        assert c.post(f"/api/agent/jobs/{jid}/prepared", json=REPORT, headers=agent).status_code == 409

        time.sleep(2.3)
        prep = c.post(f"/api/agent/jobs/{jid}/prepare", headers=agent)
        assert prep.status_code == 200
        assert prep.json()["job"]["command"] == "TESTCMD Maintenance in five minutes"
        assert prep.json()["job"]["countdownEndsAt"] == first_end

        bad = c.post(f"/api/agent/jobs/{jid}/prepared", json={**REPORT, "clipboardSet": False}, headers=agent)
        assert bad.status_code == 422
        bad = c.post(f"/api/agent/jobs/{jid}/prepared", json={**REPORT, "pasted": True}, headers=agent)
        assert bad.status_code == 422
        assert c.post(f"/api/agent/jobs/{jid}/prepared", json=REPORT, headers=agent).status_code == 200

        b = get_broadcast(c, caster, bid)
        assert b["status"] == "prepared"
        assert b["sentAt"] is None
        assert "NOT been run" in b["statusDetail"]

        assert c.post(f"/api/agent/jobs/{jid}/confirm", headers=agent).status_code == 200
        assert c.post(f"/api/agent/jobs/{jid}/confirm", headers=agent).status_code == 200
        b = get_broadcast(c, caster, bid)
        assert b["status"] == "sent"
        assert b["deliveryMode"] == "agent-operator"
        assert b["sentAt"] is not None
        assert "not verified" in b["statusDetail"].lower()
        assert c.post(f"/api/agent/jobs/{jid}/cancel", json={"reason": "operator"}, headers=agent).status_code == 409
        assert c.get("/api/agent/jobs", headers=agent).json()["jobs"] == []
        assert c.get("/api/history", params={"status": "sent"}, headers=caster).json()["total"] == 1
    finally:
        ws_ctx.__exit__(None, None, None)


def test_agent_cancel_during_countdown_stops_everything(world):
    c, caster, agent, server = world["client"], world["caster"], world["agent"], world["server"]
    ws_ctx, ws = open_agent_ws(c, agent)
    try:
        bid = send_broadcast(c, caster, server).json()["id"]
        jid = ws.receive_json()["data"]["id"]
        c.post(f"/api/agent/jobs/{jid}/claim", headers=agent)
        c.post(f"/api/agent/jobs/{jid}/countdown", headers=agent)
        assert c.post(f"/api/agent/jobs/{jid}/cancel", json={"reason": "operator"}, headers=agent).status_code == 200
        time.sleep(2.3)
        assert c.post(f"/api/agent/jobs/{jid}/prepare", headers=agent).status_code == 409
        b = get_broadcast(c, caster, bid)
        assert b["status"] == "cancelled" and b["sentAt"] is None
    finally:
        ws_ctx.__exit__(None, None, None)


def test_web_cancel_notifies_agent_and_blocks_progress(world):
    c, caster, agent, server = world["client"], world["caster"], world["agent"], world["server"]
    ws_ctx, ws = open_agent_ws(c, agent)
    try:
        bid = send_broadcast(c, caster, server).json()["id"]
        jid = ws.receive_json()["data"]["id"]
        c.post(f"/api/agent/jobs/{jid}/claim", headers=agent)
        c.post(f"/api/agent/jobs/{jid}/countdown", headers=agent)
        r = c.post(f"/api/broadcasts/{bid}/cancel", headers=caster)
        assert r.status_code == 200 and r.json()["status"] == "cancelled"
        event = ws.receive_json()
        assert event["type"] == "job.cancelled" and event["data"]["id"] == jid
        time.sleep(2.3)
        assert c.post(f"/api/agent/jobs/{jid}/prepare", headers=agent).status_code == 409
        assert c.post(f"/api/agent/jobs/{jid}/confirm", headers=agent).status_code == 409
        assert c.post(f"/api/broadcasts/{bid}/cancel", headers=caster).status_code == 409
    finally:
        ws_ctx.__exit__(None, None, None)


def test_web_cancel_of_prepared_job_stops_confirmation(world):
    c, caster, agent, server = world["client"], world["caster"], world["agent"], world["server"]
    ws_ctx, ws = open_agent_ws(c, agent)
    try:
        bid = send_broadcast(c, caster, server).json()["id"]
        jid = ws.receive_json()["data"]["id"]
        c.post(f"/api/agent/jobs/{jid}/claim", headers=agent)
        c.post(f"/api/agent/jobs/{jid}/countdown", headers=agent)
        time.sleep(2.3)
        c.post(f"/api/agent/jobs/{jid}/prepare", headers=agent)
        c.post(f"/api/agent/jobs/{jid}/prepared", json=REPORT, headers=agent)
        assert c.post(f"/api/broadcasts/{bid}/cancel", headers=caster).json()["status"] == "cancelled"
        assert c.post(f"/api/agent/jobs/{jid}/confirm", headers=agent).status_code == 409
        assert get_broadcast(c, caster, bid)["sentAt"] is None
    finally:
        ws_ctx.__exit__(None, None, None)


def test_duplicate_jobs_are_prevented(world):
    c, caster, agent, server = world["client"], world["caster"], world["agent"], world["server"]
    ws_ctx, ws = open_agent_ws(c, agent)
    try:
        bid = send_broadcast(c, caster, server).json()["id"]
        ws.receive_json()
        assert c.post(f"/api/broadcasts/{bid}/send", headers=caster).status_code == 409
        assert len(c.get("/api/agent/jobs", headers=agent).json()["jobs"]) == 1

        jid = active_job(c, agent)
        c.post(f"/api/broadcasts/{bid}/cancel", headers=caster)
        ws.receive_json()
        assert c.post(f"/api/broadcasts/{bid}/send", headers=caster).status_code == 200
        jobs = c.get("/api/agent/jobs", headers=agent).json()["jobs"]
        assert len(jobs) == 1 and jobs[0]["id"] != jid and jobs[0]["attempt"] == 2
        assert c.post(f"/api/agent/jobs/{jid}/claim", headers=agent).status_code == 409
    finally:
        ws_ctx.__exit__(None, None, None)


def test_second_agent_cannot_claim_a_claimed_job(world):
    c, caster, agent, server = world["client"], world["caster"], world["agent"], world["server"]
    other = agent_headers(c, "caster", AGENT_B)
    ws_ctx, ws = open_agent_ws(c, agent)
    try:
        send_broadcast(c, caster, server)
        jid = ws.receive_json()["data"]["id"]
        assert c.post(f"/api/agent/jobs/{jid}/claim", headers=agent).status_code == 200
        assert c.post(f"/api/agent/jobs/{jid}/claim", headers=other).status_code == 409
        assert c.post(f"/api/agent/jobs/{jid}/countdown", headers=other).status_code == 409
        assert c.post(f"/api/agent/jobs/{jid}/fail", json={"code": "other", "detail": "x"}, headers=other).status_code == 409
    finally:
        ws_ctx.__exit__(None, None, None)


def test_other_users_cannot_see_or_claim_jobs(world):
    c, caster, agent, server, dev = world["client"], world["caster"], world["agent"], world["server"], world["dev"]
    make_user(c, dev, "intruder", "broadcaster", [server])
    intruder = agent_headers(c, "intruder", AGENT_B)
    ws_ctx, ws = open_agent_ws(c, agent)
    try:
        send_broadcast(c, caster, server)
        jid = ws.receive_json()["data"]["id"]
        assert c.get("/api/agent/jobs", headers=intruder).json()["jobs"] == []
        assert c.post(f"/api/agent/jobs/{jid}/claim", headers=intruder).status_code == 404
        assert c.post("/api/agent/jobs/nonexistent:1/claim", headers=intruder).status_code == 404
    finally:
        ws_ctx.__exit__(None, None, None)


def test_cross_server_broadcast_is_refused(world):
    c, caster, dev = world["client"], world["caster"], world["dev"]
    other = make_agent_server(c, dev, "Other Agent Server")
    r = send_broadcast(c, caster, other)
    assert r.status_code == 403


def test_losing_server_access_fails_the_job(world):
    c, caster, agent, server, dev = world["client"], world["caster"], world["agent"], world["server"], world["dev"]
    ws_ctx, ws = open_agent_ws(c, agent)
    try:
        bid = send_broadcast(c, caster, server).json()["id"]
        jid = ws.receive_json()["data"]["id"]
        users = c.get("/api/auth/users", headers=dev).json()
        uid = next(u["id"] for u in users if u["username"] == "caster")
        assert c.patch(f"/api/auth/users/{uid}", json={"serverIds": []}, headers=dev).status_code == 200
        agent = agent_headers(c, "caster")
        assert c.post(f"/api/agent/jobs/{jid}/claim", headers=agent).status_code == 403
        b = c.get(f"/api/broadcasts/{bid}", headers=dev).json()
        assert b["status"] == "failed" and "access" in b["statusDetail"].lower()
    finally:
        try:
            ws_ctx.__exit__(None, None, None)
        except Exception:
            pass


def test_changed_template_invalidates_queued_job(world):
    c, caster, agent, server, dev = world["client"], world["caster"], world["agent"], world["server"], world["dev"]
    ws_ctx, ws = open_agent_ws(c, agent)
    try:
        bid = send_broadcast(c, caster, server).json()["id"]
        jid = ws.receive_json()["data"]["id"]
        assert c.patch(f"/api/servers/{server}", json={"commandTemplate": "OTHER {message}"}, headers=dev).status_code == 200
        assert c.post(f"/api/agent/jobs/{jid}/claim", headers=agent).status_code == 403
        assert c.get(f"/api/broadcasts/{bid}", headers=dev).json()["status"] == "failed"
    finally:
        ws_ctx.__exit__(None, None, None)


def test_stale_queued_job_expires(world, monkeypatch):
    c, caster, agent, server = world["client"], world["caster"], world["agent"], world["server"]
    ws_ctx, ws = open_agent_ws(c, agent)
    try:
        bid = send_broadcast(c, caster, server).json()["id"]
        jid = ws.receive_json()["data"]["id"]
        real = agent_service.now
        monkeypatch.setattr(agent_service, "now", lambda: real() + timedelta(seconds=600))
        assert c.post(f"/api/agent/jobs/{jid}/claim", headers=agent).status_code == 409
        b = get_broadcast(c, caster, bid)
        assert b["status"] == "failed" and "expired" in b["statusDetail"].lower() and b["sentAt"] is None
    finally:
        ws_ctx.__exit__(None, None, None)


def test_janitor_fails_unconfirmed_prepared_jobs_as_unknown(world, monkeypatch):
    c, caster, agent, server = world["client"], world["caster"], world["agent"], world["server"]
    ws_ctx, ws = open_agent_ws(c, agent)
    try:
        bid = send_broadcast(c, caster, server).json()["id"]
        jid = ws.receive_json()["data"]["id"]
        c.post(f"/api/agent/jobs/{jid}/claim", headers=agent)
        c.post(f"/api/agent/jobs/{jid}/countdown", headers=agent)
        time.sleep(2.3)
        c.post(f"/api/agent/jobs/{jid}/prepare", headers=agent)
        c.post(f"/api/agent/jobs/{jid}/prepared", json=REPORT, headers=agent)
        real = agent_service.now
        monkeypatch.setattr(agent_service, "now", lambda: real() + timedelta(seconds=3600))
        deadline = time.time() + 8
        b = get_broadcast(c, caster, bid)
        while time.time() < deadline and b["status"] != "failed":
            time.sleep(0.5)
            b = get_broadcast(c, caster, bid)
        assert b["status"] == "failed"
        assert "unknown" in b["statusDetail"].lower() and b["sentAt"] is None
        assert c.post(f"/api/agent/jobs/{jid}/confirm", headers=agent).status_code == 409
    finally:
        ws_ctx.__exit__(None, None, None)


def test_agent_reports_failure(world):
    c, caster, agent, server = world["client"], world["caster"], world["agent"], world["server"]
    ws_ctx, ws = open_agent_ws(c, agent)
    try:
        bid = send_broadcast(c, caster, server).json()["id"]
        jid = ws.receive_json()["data"]["id"]
        c.post(f"/api/agent/jobs/{jid}/claim", headers=agent)
        r = c.post(f"/api/agent/jobs/{jid}/fail", json={"code": "no_game_window", "detail": "No Roblox window found"}, headers=agent)
        assert r.status_code == 200
        b = get_broadcast(c, caster, bid)
        assert b["status"] == "failed" and "No Roblox window" in b["statusDetail"] and b["sentAt"] is None
    finally:
        ws_ctx.__exit__(None, None, None)


def test_scheduled_agent_broadcast_is_queued_when_due(world):
    c, caster, agent, server = world["client"], world["caster"], world["agent"], world["server"]
    ws_ctx, ws = open_agent_ws(c, agent)
    try:
        when = (datetime.now(timezone.utc) + timedelta(seconds=2)).isoformat()
        r = send_broadcast(c, caster, server, scheduledFor=when)
        assert r.status_code == 201 and r.json()["status"] == "pending"
        assert c.get("/api/agent/jobs", headers=agent).json()["jobs"] == []
        assert ws.receive_json()["type"] == "job.available"
    finally:
        ws_ctx.__exit__(None, None, None)


def test_scheduled_broadcast_without_agent_fails_honestly(world):
    c, caster, server = world["client"], world["caster"], world["server"]
    when = (datetime.now(timezone.utc) + timedelta(seconds=1)).isoformat()
    bid = send_broadcast(c, caster, server, scheduledFor=when).json()["id"]
    deadline = time.time() + 10
    b = get_broadcast(c, caster, bid)
    while time.time() < deadline and b["status"] == "pending":
        time.sleep(0.5)
        b = get_broadcast(c, caster, bid)
    assert b["status"] == "failed" and "Nothing was run" in b["statusDetail"] and b["sentAt"] is None


def test_backend_restart_fails_unfinished_jobs_but_keeps_prepared(world):
    c, caster, agent, server = world["client"], world["caster"], world["agent"], world["server"]
    ws_ctx, ws = open_agent_ws(c, agent)
    try:
        first = send_broadcast(c, caster, server, message="first").json()["id"]
        jid_first = ws.receive_json()["data"]["id"]
        c.post(f"/api/agent/jobs/{jid_first}/claim", headers=agent)
        c.post(f"/api/agent/jobs/{jid_first}/countdown", headers=agent)
        time.sleep(2.3)
        c.post(f"/api/agent/jobs/{jid_first}/prepare", headers=agent)
        c.post(f"/api/agent/jobs/{jid_first}/prepared", json=REPORT, headers=agent)
        second = send_broadcast(c, caster, server, message="second").json()["id"]
        jid_second = ws.receive_json()["data"]["id"]
        c.post(f"/api/agent/jobs/{jid_second}/claim", headers=agent)
        c.portal.call(c.app.state.broadcasts.recover_interrupted)
        assert get_broadcast(c, caster, first)["status"] == "prepared"
        b = get_broadcast(c, caster, second)
        assert b["status"] == "failed" and "restarted" in b["statusDetail"].lower()
        assert c.post(f"/api/agent/jobs/{jid_first}/confirm", headers=agent).status_code == 200
        assert c.post(f"/api/agent/jobs/{jid_second}/countdown", headers=agent).status_code == 409
    finally:
        ws_ctx.__exit__(None, None, None)


def test_presence_endpoint_and_token_refresh(world):
    c, caster, agent = world["client"], world["caster"], world["agent"]
    assert c.get("/api/agents/status", headers=caster).json()["connected"] is False
    ws_ctx, ws = open_agent_ws(c, agent)
    try:
        status = c.get("/api/agents/status", headers=caster).json()
        assert status["connected"] is True and status["agents"][0]["hostname"] == "TESTPC"
        refreshed = c.post("/api/agent/refresh", headers=agent)
        assert refreshed.status_code == 200
        assert c.get("/api/agent/jobs", headers=agent).status_code == 401
        assert c.get("/api/agent/jobs", headers=bearer(refreshed.json()["accessToken"])).status_code == 200
    finally:
        ws_ctx.__exit__(None, None, None)
    deadline = time.time() + 5
    while time.time() < deadline and c.get("/api/agents/status", headers=caster).json()["connected"]:
        time.sleep(0.2)
    assert c.get("/api/agents/status", headers=caster).json()["connected"] is False


def test_integration_servers_unchanged(client):
    dev = user_login(client)
    sid = client.post("/api/servers", json={"name": "Classic"}, headers=dev).json()["id"]
    b = send_broadcast(client, dev, sid)
    assert b.status_code == 201
    assert b.json()["status"] == "pending" and b.json()["delivery"] == "integration"
    assert client.post(f"/api/broadcasts/{b.json()['id']}/cancel", headers=dev).json()["status"] == "cancelled"
