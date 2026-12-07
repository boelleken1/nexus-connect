import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from mongomock_motor import AsyncMongoMockClient

import app.database as database
from app.config import get_settings
from app.middleware.security import limiter
from app.static import mount_frontend

PASSWORD = "first-owner-password"


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def shared_db(monkeypatch):
    mock = AsyncMongoMockClient()
    monkeypatch.setattr(database, "AsyncIOMotorClient", lambda *a, **k: mock)
    settings = get_settings()
    monkeypatch.setattr(settings, "bootstrap_username", None)
    monkeypatch.setattr(settings, "bootstrap_password", None)
    monkeypatch.setattr(settings, "jwt_secret", "")
    return mock


def start(shared_db):
    from app.main import app

    limiter.clear()
    get_settings().jwt_secret = ""
    return TestClient(app)


def test_first_run_setup_creates_owner_once(shared_db):
    with start(shared_db) as client:
        assert client.get("/api/setup/status").json() == {"needed": True}
        assert client.post("/api/setup", json={"username": "owner", "password": "short"}).status_code == 422
        r = client.post("/api/setup", json={"username": "owner", "password": PASSWORD, "email": "owner@example.com"})
        assert r.status_code == 201, r.text
        body = r.json()
        assert body["user"]["role"] == "developer" and body["user"]["email"] == "owner@example.com"
        assert "passwordHash" not in body["user"]
        assert client.get("/api/auth/me", headers=bearer(body["accessToken"])).status_code == 200
        assert client.get("/api/setup/status").json() == {"needed": False}
        again = client.post("/api/setup", json={"username": "intruder", "password": "another-long-password"})
        assert again.status_code == 409
        login = client.post("/api/auth/login", json={"username": "owner@example.com", "password": PASSWORD})
        assert login.status_code == 200


def test_setup_closed_when_an_account_already_exists(client):
    assert client.get("/api/setup/status").json() == {"needed": False}
    r = client.post("/api/setup", json={"username": "intruder", "password": "another-long-password"})
    assert r.status_code == 409


def test_jwt_secret_is_generated_stored_and_survives_restart(shared_db):
    with start(shared_db) as client:
        token = client.post("/api/setup", json={"username": "owner", "password": PASSWORD}).json()["accessToken"]
        first = get_settings().jwt_secret
        assert len(first) >= 40
        stored = client.portal.call(lambda: database.get_db().appConfig.find_one({"_id": "secrets"}))
        assert stored["jwtSecret"] == first
    with start(shared_db) as client:
        assert get_settings().jwt_secret == first
        assert client.get("/api/auth/me", headers=bearer(token)).status_code == 200


def test_sso_ids_are_saved_in_the_database_by_admins_only(client):
    limiter.clear()
    admin = bearer(client.post("/api/auth/login", json={"username": "devuser", "password": "correct-horse-battery"}).json()["accessToken"])
    client.post("/api/auth/users", headers=admin, json={"username": "viewer1", "password": "viewer-long-password", "role": "viewer"})
    limiter.clear()
    viewer = bearer(client.post("/api/auth/login", json={"username": "viewer1", "password": "viewer-long-password"}).json()["accessToken"])
    assert client.get("/api/admin/sso").status_code == 401
    assert client.get("/api/admin/sso", headers=viewer).status_code == 403
    assert client.put("/api/admin/sso", headers=viewer, json={"googleClientId": "x"}).status_code == 403

    saved = client.put(
        "/api/admin/sso",
        headers=admin,
        json={"googleClientId": "db-google.apps.googleusercontent.com", "appleClientId": "db.apple", "appleRedirectUri": "https://nexus.example/cb", "allowSignup": True},
    )
    assert saved.status_code == 200
    providers = client.get("/api/auth/providers").json()
    assert providers["google"]["clientId"] == "db-google.apps.googleusercontent.com"
    assert providers["apple"] == {"clientId": "db.apple", "redirectUri": "https://nexus.example/cb"}
    assert providers["signup"] is True

    bad = client.put("/api/admin/sso", headers=admin, json={"googleClientId": "g", "appleClientId": "a", "appleRedirectUri": "http://evil.example/cb"})
    assert bad.status_code == 422
    spaced = client.put("/api/admin/sso", headers=admin, json={"googleClientId": "has space"})
    assert spaced.status_code == 422

    cleared = client.put("/api/admin/sso", headers=admin, json={})
    assert cleared.status_code == 200
    again = client.get("/api/auth/providers").json()
    assert again["google"] == {"clientId": "test-google-client"}
    assert again["signup"] is False


def test_nonce_uses_database_configured_provider(client):
    limiter.clear()
    admin = bearer(client.post("/api/auth/login", json={"username": "devuser", "password": "correct-horse-battery"}).json()["accessToken"])
    client.put("/api/admin/sso", headers=admin, json={"googleClientId": "only-in-db"})
    limiter.clear()
    assert client.post("/api/auth/sso/nonce", json={"provider": "google"}).status_code == 200


@pytest.fixture()
def web(tmp_path):
    site = tmp_path / "site"
    site.mkdir()
    (site / "index.html").write_text("<!doctype html><title>Nexus</title>")
    (site / "assets").mkdir()
    (site / "assets" / "app.js").write_text("console.log(1)")
    (tmp_path / "secret.txt").write_text("top secret")
    app = FastAPI()

    @app.get("/api/ping")
    async def ping():
        return {"ok": True}

    mount_frontend(app, site)
    return TestClient(app)


def test_frontend_is_served_with_spa_fallback(web):
    assert "Nexus" in web.get("/").text
    assert "Nexus" in web.get("/servers/42").text
    js = web.get("/assets/app.js")
    assert js.status_code == 200 and "immutable" in js.headers["cache-control"]
    assert web.get("/api/ping").json() == {"ok": True}


def test_frontend_never_serves_files_outside_the_web_dir(web):
    for path in ("/../secret.txt", "/%2e%2e/secret.txt", "/..%2fsecret.txt", "/assets/../../secret.txt"):
        r = web.get(path)
        assert "top secret" not in r.text


def test_unknown_api_paths_are_json_404_not_the_website(web):
    r = web.get("/api/nope")
    assert r.status_code == 404 and r.headers["content-type"].startswith("application/json")
    assert web.get("/health/x").status_code == 404
