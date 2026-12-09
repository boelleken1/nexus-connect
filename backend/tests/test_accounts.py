from app.middleware.security import limiter
from tests.helpers import APP_UA, BROWSER_UA, OWNER_PASSWORD, USER_PASSWORD, admin, bearer, login_token, make_user, user_headers


def patch(client, headers, user_id, body):
    limiter.clear()
    return client.patch(f"/api/auth/users/{user_id}", headers=headers, json=body)


def test_admin_cannot_create_an_owner(client):
    h = admin(client)
    make_user(client, h, "boss", "admin", "boss@example.com")
    boss = user_headers(client, "boss")
    limiter.clear()
    r = client.post("/api/auth/users", headers=boss, json={"username": "sneaky", "password": USER_PASSWORD, "role": "owner", "confirmPassword": USER_PASSWORD})
    assert r.status_code == 403
    assert "owner" in r.json()["detail"].lower()


def test_owner_creates_another_owner_only_with_password(client):
    h = admin(client)
    limiter.clear()
    r = client.post("/api/auth/users", headers=h, json={"username": "second", "password": USER_PASSWORD, "role": "owner"})
    assert r.status_code == 403
    limiter.clear()
    r = client.post("/api/auth/users", headers=h, json={"username": "second", "password": USER_PASSWORD, "role": "owner", "confirmPassword": "wrong-password-value"})
    assert r.status_code == 403
    made = make_user(client, h, "second", "owner", "second@example.com", confirm=OWNER_PASSWORD)
    assert made["role"] == "owner"


def test_nobody_can_promote_themselves_or_via_update_without_being_owner(client):
    h = admin(client)
    user = make_user(client, h, "boss", "admin", "boss@example.com")
    boss = user_headers(client, "boss")
    assert patch(client, boss, user["id"], {"role": "owner", "confirmPassword": USER_PASSWORD}).status_code in (400, 403)
    target = make_user(client, h)
    assert patch(client, boss, target["id"], {"role": "owner", "confirmPassword": USER_PASSWORD}).status_code == 403


def test_owner_promotes_with_password(client):
    h = admin(client)
    target = make_user(client, h)
    assert patch(client, h, target["id"], {"role": "owner"}).status_code == 403
    ok = patch(client, h, target["id"], {"role": "owner", "confirmPassword": OWNER_PASSWORD})
    assert ok.status_code == 200 and ok.json()["role"] == "owner"


def test_transfer_ownership(client):
    h = admin(client)
    target = make_user(client, h)
    limiter.clear()
    assert client.post("/api/auth/transfer-ownership", headers=h, json={"userId": target["id"], "password": "nope-nope-nope"}).status_code == 403
    limiter.clear()
    r = client.post("/api/auth/transfer-ownership", headers=h, json={"userId": target["id"], "password": OWNER_PASSWORD})
    assert r.status_code == 200 and r.json()["role"] == "owner"
    me = client.get("/api/auth/me", headers=h).json()
    assert me["role"] == "admin"
    limiter.clear()
    again = client.post("/api/auth/transfer-ownership", headers=h, json={"userId": target["id"], "password": OWNER_PASSWORD})
    assert again.status_code == 403


def test_cannot_remove_the_last_owner(client):
    h = admin(client)
    second = make_user(client, h, "second", "owner", "second@example.com", confirm=OWNER_PASSWORD)
    second_h = user_headers(client, "second")
    me = client.get("/api/auth/me", headers=h).json()
    r = patch(client, second_h, me["id"], {"role": "admin", "confirmPassword": USER_PASSWORD})
    assert r.status_code == 200
    r = patch(client, h, second["id"], {"disabled": True, "confirmPassword": OWNER_PASSWORD})
    assert r.status_code in (400, 403, 409)


def test_non_owner_must_use_the_app(client):
    h = admin(client)
    make_user(client, h)
    limiter.clear()
    r = client.post("/api/auth/login", headers=BROWSER_UA, json={"username": "alice", "password": USER_PASSWORD})
    assert r.status_code == 403 and r.json()["detail"] == "app_required"
    token = login_token(client, "alice", USER_PASSWORD, APP_UA)
    browser = {**bearer(token), **BROWSER_UA}
    assert client.get("/api/auth/me", headers=browser).status_code == 403
    assert client.get("/api/auth/me", headers={**bearer(token), **APP_UA}).status_code == 200


def test_owner_can_use_a_normal_browser(client):
    limiter.clear()
    r = client.post("/api/auth/login", headers=BROWSER_UA, json={"username": "devuser", "password": OWNER_PASSWORD})
    assert r.status_code == 200
    token = r.json()["accessToken"]
    assert client.get("/api/auth/me", headers={**bearer(token), **BROWSER_UA}).status_code == 200


def test_owner_can_switch_the_app_only_rule_off(client):
    h = admin(client)
    make_user(client, h)
    assert client.put("/api/admin/access", headers=h, json={"appOnly": False}).status_code == 200
    limiter.clear()
    r = client.post("/api/auth/login", headers=BROWSER_UA, json={"username": "alice", "password": USER_PASSWORD})
    assert r.status_code == 200


def test_only_owner_changes_access_and_command(client):
    h = admin(client)
    make_user(client, h, "boss", "admin", "boss@example.com")
    boss = user_headers(client, "boss")
    assert client.put("/api/admin/access", headers=boss, json={"appOnly": False}).status_code == 403
    assert client.put("/api/admin/command", headers=boss, json={"template": "x {message}"}).status_code == 403
    assert client.put("/api/admin/mail", headers=boss, json={"host": "smtp.example.com"}).status_code == 403


def test_viewer_cannot_list_users(client):
    h = admin(client)
    make_user(client, h)
    assert client.get("/api/auth/users", headers=user_headers(client)).status_code == 403


def test_setup_refuses_requests_that_came_through_a_proxy(shared_empty):
    client = shared_empty
    r = client.post(
        "/api/setup",
        headers={"x-forwarded-for": "203.0.113.9"},
        json={"username": "owner", "password": "first-owner-password"},
    )
    assert r.status_code == 403
    assert client.get("/api/setup/status", headers={"cf-connecting-ip": "203.0.113.9"}).json() == {"needed": True, "allowed": False}
    ok = client.post("/api/setup", json={"username": "owner", "password": "first-owner-password"})
    assert ok.status_code == 201 and ok.json()["user"]["role"] == "owner"
