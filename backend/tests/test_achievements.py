from app.middleware.security import limiter
from tests.helpers import admin


def owner_of(client):
    limiter.clear()
    return admin(client)


def test_nothing_unlocked_at_first(client):
    owner = owner_of(client)
    r = client.get("/api/achievements", headers=owner)
    assert r.status_code == 200
    assert r.json()["unlocked"] == {}
    assert set(r.json()["themes"]) == {"normal", "christmas"}


def test_unlock_is_saved_once_and_unlocks_its_theme(client):
    owner = owner_of(client)
    first = client.post("/api/achievements/hidden_frequency/unlock", headers=owner)
    assert first.json()["newlyUnlocked"] is True
    assert first.json()["event"]["theme"] == "aurora"
    again = client.post("/api/achievements/hidden_frequency/unlock", headers=owner)
    assert again.json()["newlyUnlocked"] is False
    got = client.get("/api/achievements", headers=owner).json()
    assert list(got["unlocked"]) == ["hidden_frequency"]
    assert "aurora" in got["themes"]


def test_time_traveller_unlocks_nostalgia(client):
    owner = owner_of(client)
    r = client.post("/api/achievements/digital_time_traveller/unlock", headers=owner)
    assert r.json()["event"]["theme"] == "nostalgia"
    assert "nostalgia" in r.json()["themes"]


def test_agent_only_and_final_cannot_be_unlocked_directly(client):
    owner = owner_of(client)
    for key in ("ghost_in_the_machine", "beyond_the_application", "final_secret", "nope"):
        r = client.post(f"/api/achievements/{key}/unlock", headers=owner)
        assert r.status_code == 403


def test_locked_theme_cannot_be_chosen_until_unlocked(client):
    owner = owner_of(client)
    r = client.patch("/api/settings", json={"appearance": {"skin": "matrix"}}, headers=owner)
    assert r.status_code == 403
    r = client.patch("/api/settings", json={"appearance": {"skin": "christmas"}}, headers=owner)
    assert r.json()["appearance"]["skin"] == "christmas"
    client.post("/api/achievements/the_matrix/unlock", headers=owner)
    r = client.patch("/api/settings", json={"appearance": {"skin": "matrix"}}, headers=owner)
    assert r.status_code == 200
    r = client.patch("/api/settings", json={"appearance": {"skin": "normal"}}, headers=owner)
    assert r.json()["appearance"]["skin"] == "normal"


def test_beyond_needs_both_parts(client):
    owner = owner_of(client)
    a = client.post("/api/achievements/progress", json={"key": "beyond.app"}, headers=owner)
    assert a.json()["newlyUnlocked"] is False
    b = client.post("/api/achievements/progress", json={"key": "beyond.agent"}, headers=owner)
    assert b.json()["newlyUnlocked"] is True
    assert b.json()["event"]["id"] == "beyond_the_application"
    assert "beyond" in b.json()["themes"]


def test_final_secret_needs_everything_and_the_right_code(client):
    owner = owner_of(client)
    r = client.post("/api/achievements/final", json={"code": "WALTERANDZT"}, headers=owner)
    assert r.status_code == 403
    from app.database import get_db
    from app.services import achievements as svc

    uid = client.get("/api/auth/me", headers=owner).json()["id"]

    async def fill():
        for key in svc.FINAL_REQUIRES:
            await svc.unlock(get_db(), uid, key)

    client.portal.call(fill)
    bad = client.post("/api/achievements/final", json={"code": "wrong"}, headers=owner)
    assert bad.status_code == 400
    ok = client.post("/api/achievements/final", json={"code": "walter and zt"}, headers=owner)
    assert ok.json()["newlyUnlocked"] is True


def test_system_info_has_no_secrets(client):
    owner = owner_of(client)
    r = client.get("/api/system/info", headers=owner)
    body = r.json()
    assert set(body) == {"version", "uptimeSeconds", "modules", "status", "realtimeConnections"}
    assert body["status"] == "ok"


def test_agent_eggs_unlock_and_tell_the_web_app(client):
    from types import SimpleNamespace

    from app.websocket.routes import handle_agent_egg

    owner = owner_of(client)
    uid = client.get("/api/auth/me", headers=owner).json()["id"]
    sent = []

    class Hub:
        async def send_to_user(self, user_id, event):
            sent.append((user_id, event))

    app = SimpleNamespace(state=SimpleNamespace(hub=Hub()))

    async def run():
        await handle_agent_egg(app, uid, "ghost")
        await handle_agent_egg(app, uid, "ghost")
        await handle_agent_egg(app, uid, "other")
        await handle_agent_egg(app, uid, "beyond")

    client.portal.call(run)
    assert [e["data"]["id"] for _, e in sent] == ["ghost_in_the_machine"]
    got = client.get("/api/achievements", headers=owner).json()
    assert "ghost" in got["themes"]
    client.post("/api/achievements/progress", json={"key": "beyond.app"}, headers=owner)
    assert "beyond" in client.get("/api/achievements", headers=owner).json()["themes"]


def test_broadcast_stats_counts_past_one_hundred(client):
    from datetime import datetime, timedelta, timezone

    from app.database import get_db

    owner = owner_of(client)
    now = datetime.now(timezone.utc)

    async def fill():
        db = get_db()
        docs = [{"message": f"m{i}", "status": "sent", "createdAt": now} for i in range(130)]
        docs.append({"message": "old", "status": "sent", "createdAt": now - timedelta(days=2)})
        await db.broadcasts.insert_many(docs)

    client.portal.call(fill)
    since = (now - timedelta(hours=1)).isoformat().replace("+00:00", "Z")
    r = client.get("/api/broadcasts/stats", params={"since": since}, headers=owner)
    assert r.status_code == 200
    assert r.json()["count"] == 130


def test_display_name_rejects_emoji(client):
    from app.schemas.schemas import name_problem, safe_display_name

    assert name_problem("Liam O'Neil-2") is None
    assert name_problem("Zoë Müller") is None
    assert name_problem("Liam 😀") is not None
    assert safe_display_name("Li😀am ✨ 7") == "Liam 7"
