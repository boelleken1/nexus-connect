import pytest

from app.api import shell as shell_api
from app.services import shell_bridge
from tests.helpers import admin, make_user, user_headers


class FakeBridge:
    def __init__(self) -> None:
        self.checked = 0
        self.installed = 0
        self.joined: list[str] = []
        self.can = True
        self.update = {"state": "ready", "canInstall": True}

    def snapshot(self):
        return {"version": "1.0.0", "update": self.update, "agent": {"state": "waiting", "detail": ""}, "connection": {"mode": "host", "url": ""}}

    def check_updates(self):
        self.checked += 1
        return self.snapshot()

    def install_update(self):
        if self.update["canInstall"]:
            self.installed += 1
            self.update = {"state": "installing", "canInstall": False}
        return self.snapshot()

    def can_join(self):
        return self.can

    def join_server(self, url):
        if "bad" in url:
            raise ValueError("The address is not valid")
        self.joined.append(url)
        return True


@pytest.fixture
def bridge():
    fake = FakeBridge()
    shell_bridge.register(fake)
    yield fake
    shell_bridge.register(None)


def test_shell_is_hidden_when_not_running_inside_the_app(client):
    h = admin(client)
    assert client.get("/api/shell", headers=h).status_code == 404


def test_only_the_owner_sees_and_controls_updates(client, bridge, monkeypatch):
    monkeypatch.setattr(shell_api, "is_local_request", lambda request: True)
    h = admin(client)
    make_user(client, h)
    user = user_headers(client)
    assert client.get("/api/shell").status_code == 401
    assert client.get("/api/shell", headers=user).status_code == 403
    assert client.post("/api/shell/update/check", headers=user).status_code == 403
    assert client.get("/api/shell", headers=h).json()["version"] == "1.0.0"
    assert client.post("/api/shell/update/check", headers=h).status_code == 200 and bridge.checked == 1
    assert client.post("/api/shell/update/install", headers=h).status_code == 200 and bridge.installed == 1
    bridge.update = {"state": "latest", "canInstall": False}
    assert client.post("/api/shell/update/install", headers=h).status_code == 409


def test_updates_cannot_be_driven_from_another_computer(client, bridge, monkeypatch):
    monkeypatch.setattr(shell_api, "is_local_request", lambda request: False)
    h = admin(client)
    assert client.post("/api/shell/update/check", headers=h).status_code == 403
    assert client.post("/api/shell/update/install", headers=h).status_code == 403
    assert bridge.checked == 0 and bridge.installed == 0


def test_joining_another_server_is_only_for_a_fresh_install(client, bridge, monkeypatch):
    monkeypatch.setattr(shell_api, "is_local_request", lambda request: True)
    admin(client)
    r = client.post("/api/shell/join", json={"url": "http://friend.example:8080"})
    assert r.status_code == 409 and "already has an owner" in r.json()["detail"]
    assert bridge.joined == []


def test_fresh_install_can_join_and_bad_addresses_are_refused(shared_empty, bridge, monkeypatch):
    client = shared_empty
    monkeypatch.setattr(shell_api, "is_local_request", lambda request: True)
    status = client.get("/api/setup/status").json()
    assert status["needed"] is True and status["canJoin"] is True
    assert client.post("/api/shell/join", json={"url": "bad"}).status_code == 422
    ok = client.post("/api/shell/join", json={"url": "http://friend.example:8080"})
    assert ok.status_code == 200 and bridge.joined == ["http://friend.example:8080"]
    bridge.can = False
    assert client.get("/api/setup/status").json()["canJoin"] is False
