from tests.helpers import admin


def test_repeat_creates_auto_broadcasts_and_stops(client, monkeypatch):
    h = admin(client)

    async def online(user_id):
        return True

    monkeypatch.setattr(client.app.state.agents, "is_online", online)
    r = client.post("/api/repeats", json={"message": "Join us 🎄", "intervalMinutes": 5, "durationMinutes": 60}, headers=h)
    assert r.status_code == 201, r.text
    assert r.json()["active"] is True
    assert client.post("/api/repeats", json={"message": "again", "intervalMinutes": 5}, headers=h).status_code == 409

    client.portal.call(client.app.state.repeats.tick)
    docs = client.get("/api/broadcasts", headers=h).json()
    assert len(docs) == 1
    assert docs[0]["message"] == "Join us 🎄"
    assert docs[0]["auto"] is True
    assert client.get("/api/repeats", headers=h).json()["runs"] == 1

    client.portal.call(client.app.state.repeats.tick)
    assert len(client.get("/api/broadcasts", headers=h).json()) == 1

    stopped = client.delete("/api/repeats", headers=h)
    assert stopped.status_code == 200
    assert stopped.json()["active"] is False
    assert client.delete("/api/repeats", headers=h).status_code == 404


def test_repeat_needs_an_agent(client):
    h = admin(client)
    r = client.post("/api/repeats", json={"message": "hi", "intervalMinutes": 5}, headers=h)
    assert r.status_code == 409
