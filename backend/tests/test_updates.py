import pytest

from app.middleware.security import limiter
from app.services import updates
from tests.test_sso import admin, bearer, make_user

RELEASE = {
    "tag_name": "v0.2.0",
    "name": "Nexus Connect 0.2.0",
    "html_url": "https://github.com/acme/nexus-connect/releases/tag/v0.2.0",
    "published_at": "2026-12-01T10:00:00Z",
    "body": "Faster broadcasts",
    "assets": [
        {"name": "other.zip", "browser_download_url": "https://github.com/acme/nexus-connect/releases/download/v0.2.0/other.zip"},
        {"name": "NexusConnectSetup.exe", "browser_download_url": "https://github.com/acme/nexus-connect/releases/download/v0.2.0/NexusConnectSetup.exe"},
    ],
}


@pytest.fixture(autouse=True)
def reset_cache():
    updates.clear_cache()
    yield
    updates.clear_cache()


@pytest.fixture()
def feed(monkeypatch):
    state = {"release": RELEASE, "calls": 0, "error": None}

    async def fake(repo):
        state["calls"] += 1
        assert repo == "acme/nexus-connect"
        if state["error"]:
            raise state["error"]
        return state["release"]

    monkeypatch.setattr(updates, "fetch_release", fake)
    return state


def set_repo(client, headers, repo="acme/nexus-connect"):
    limiter.clear()
    return client.put("/api/admin/update", headers=headers, json={"repo": repo})


def test_version_parsing():
    assert updates.parse_version("v1.2.3") == (1, 2, 3)
    assert updates.parse_version("1.2") == (1, 2, 0)
    assert updates.parse_version("nightly") is None
    assert updates.is_newer("0.10.0", "0.9.9")
    assert not updates.is_newer("0.1.0", "0.1.0")
    assert not updates.is_newer("weird", "0.1.0")


def test_nothing_configured_means_no_update(client):
    h = admin(client)
    body = client.get("/api/update", headers=h).json()
    assert body["available"] is False and body["latest"] is None and body["error"] is None


def test_update_available_with_installer_link(client, feed):
    h = admin(client)
    assert set_repo(client, h).json()["repo"] == "acme/nexus-connect"
    body = client.get("/api/update", headers=h).json()
    assert body["available"] is True
    assert body["latest"] == "0.2.0"
    assert body["downloadUrl"].endswith("/NexusConnectSetup.exe")
    assert body["notes"] == "Faster broadcasts"


def test_same_version_is_not_an_update(client, feed):
    h = admin(client)
    set_repo(client, h)
    feed["release"] = {**RELEASE, "tag_name": "v0.1.0"}
    assert client.get("/api/update", headers=h).json()["available"] is False


def test_result_is_cached_and_check_now_refreshes(client, feed):
    h = admin(client)
    set_repo(client, h)
    client.get("/api/update", headers=h)
    client.get("/api/update", headers=h)
    assert feed["calls"] == 1
    limiter.clear()
    assert client.post("/api/admin/update/check", headers=h).status_code == 200
    assert feed["calls"] == 2


def test_failure_is_reported_not_raised(client, feed):
    h = admin(client)
    set_repo(client, h)
    feed["error"] = LookupError("No published release was found for that repository")
    body = client.get("/api/update", headers=h).json()
    assert body["available"] is False
    assert "No published release" in body["error"]


def test_non_github_links_are_dropped(client, feed):
    h = admin(client)
    set_repo(client, h)
    feed["release"] = {**RELEASE, "html_url": "https://evil.example/x", "assets": [{"name": "NexusConnectSetup.exe", "browser_download_url": "http://evil.example/a.exe"}]}
    body = client.get("/api/update", headers=h).json()
    assert body["downloadUrl"] is None and body["pageUrl"] is None


def test_repo_validation_and_normalising(client):
    h = admin(client)
    assert set_repo(client, h, "https://github.com/acme/nexus-connect.git").json()["repo"] == "acme/nexus-connect"
    assert set_repo(client, h, "not a repo").status_code == 422
    assert set_repo(client, h, "../../etc").status_code == 422
    assert set_repo(client, h, "").json()["repo"] is None


def test_only_admins_change_settings_but_viewers_see_status(client, feed):
    h = admin(client)
    set_repo(client, h)
    make_user(client, h)
    limiter.clear()
    token = client.post("/api/auth/login", json={"username": "alice", "password": "alice-long-password"}).json()["accessToken"]
    viewer = bearer(token)
    assert client.get("/api/update", headers=viewer).json()["available"] is True
    limiter.clear()
    assert client.put("/api/admin/update", headers=viewer, json={"repo": "x/y"}).status_code == 403
    assert client.post("/api/admin/update/check", headers=viewer).status_code == 403


def test_status_requires_sign_in(client):
    assert client.get("/api/update").status_code == 401
