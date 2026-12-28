from app.middleware.security import limiter
from tests.helpers import APP_UA, BROWSER_UA, OWNER_PASSWORD, USER_PASSWORD, admin, bearer, login_token, make_user, user_headers


def patch(client, headers, user_id, body):
    limiter.clear()
    return client.patch(f"/api/auth/users/{user_id}", headers=headers, json=body)


def test_nobody_can_create_an_owner_by_invite_or_role_change(client):
    h = admin(client)
<<<<<<< HEAD
    boss = make_user(client, h, "boss", "user", "boss@example.com")
=======
    boss = make_user(client, h, "boss", "admin", "boss@example.com")
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    limiter.clear()
    assert client.post("/api/auth/invites", headers=h, json={"email": "x@example.com", "role": "owner"}).status_code == 422
    target = make_user(client, h)
    assert patch(client, h, target["id"], {"role": "owner"}).status_code == 422
    boss_h = user_headers(client, "boss")
<<<<<<< HEAD
    assert patch(client, boss_h, target["id"], {"role": "owner"}).status_code == 403
    assert patch(client, boss_h, boss["id"], {"role": "user"}).status_code == 403
=======
    assert patch(client, boss_h, target["id"], {"role": "owner"}).status_code == 422
    assert patch(client, boss_h, boss["id"], {"role": "viewer"}).status_code == 400
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d


def test_the_owner_cannot_be_changed_or_removed_except_by_transfer(client):
    h = admin(client)
    owner_id = client.get("/api/auth/me", headers=h).json()["id"]
<<<<<<< HEAD
    make_user(client, h, "boss", "user", "boss@example.com")
=======
    boss = make_user(client, h, "boss", "admin", "boss@example.com")
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    boss_h = user_headers(client, "boss")
    assert patch(client, boss_h, owner_id, {"disabled": True}).status_code == 403
    limiter.clear()
    assert client.delete(f"/api/auth/users/{owner_id}", headers=boss_h).status_code == 403
<<<<<<< HEAD
    assert patch(client, h, owner_id, {"role": "user"}).status_code in (400, 403)
=======
    assert patch(client, h, owner_id, {"role": "admin"}).status_code in (400, 403)
    assert boss["role"] == "admin"
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d


def test_only_one_owner_exists_after_a_transfer(client):
    h = admin(client)
    target = make_user(client, h)
    limiter.clear()
    assert client.post("/api/auth/transfer-ownership", headers=h, json={"userId": target["id"], "password": "nope-nope-nope"}).status_code == 403
    limiter.clear()
    r = client.post("/api/auth/transfer-ownership", headers=h, json={"userId": target["id"], "password": OWNER_PASSWORD})
    assert r.status_code == 200 and r.json()["role"] == "owner"
<<<<<<< HEAD
    assert client.get("/api/auth/me", headers=h).json()["role"] == "user"
=======
    assert client.get("/api/auth/me", headers=h).json()["role"] == "admin"
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    new_owner = user_headers(client, "alice")
    users = client.get("/api/auth/users", headers=new_owner).json()
    assert [u["username"] for u in users if u["role"] == "owner"] == ["alice"]
    limiter.clear()
    again = client.post("/api/auth/transfer-ownership", headers=h, json={"userId": target["id"], "password": OWNER_PASSWORD})
    assert again.status_code == 403


<<<<<<< HEAD
def test_a_user_cannot_remove_anyone_but_the_owner_can(client):
    h = admin(client)
    boss = make_user(client, h, "boss", "user", "boss@example.com")
    peer = make_user(client, h, "peer", "user", "peer@example.com")
    low = make_user(client, h, "low", "user", "low@example.com")
=======
def test_admin_can_remove_a_lower_user_but_not_a_peer(client):
    h = admin(client)
    boss = make_user(client, h, "boss", "admin", "boss@example.com")
    peer = make_user(client, h, "peer", "admin", "peer@example.com")
    low = make_user(client, h, "low", "viewer", "low@example.com")
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    boss_h = user_headers(client, "boss")
    limiter.clear()
    assert client.delete(f"/api/auth/users/{peer['id']}", headers=boss_h).status_code == 403
    limiter.clear()
<<<<<<< HEAD
    assert client.delete(f"/api/auth/users/{boss['id']}", headers=boss_h).status_code == 403
    limiter.clear()
    assert client.delete(f"/api/auth/users/{low['id']}", headers=h).status_code == 204
=======
    assert client.delete(f"/api/auth/users/{boss['id']}", headers=boss_h).status_code == 400
    limiter.clear()
    assert client.delete(f"/api/auth/users/{low['id']}", headers=boss_h).status_code == 204
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    names = [u["username"] for u in client.get("/api/auth/users", headers=h).json()]
    assert "low" not in names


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
<<<<<<< HEAD
    make_user(client, h, "boss", "user", "boss@example.com")
=======
    make_user(client, h, "boss", "admin", "boss@example.com")
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    boss = user_headers(client, "boss")
    assert client.put("/api/admin/access", headers=boss, json={"appOnly": False}).status_code == 403
    assert client.put("/api/admin/command", headers=boss, json={"template": "x {message}"}).status_code == 403


<<<<<<< HEAD
def test_user_cannot_list_users(client):
=======
def test_viewer_cannot_list_users(client):
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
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
<<<<<<< HEAD
    assert client.get("/api/setup/status", headers={"cf-connecting-ip": "203.0.113.9"}).json() == {"needed": True, "allowed": False, "canJoin": False}
    ok = client.post("/api/setup", json={"username": "owner", "password": "first-owner-password"})
    assert ok.status_code == 201 and ok.json()["user"]["role"] == "owner"


def test_startup_keeps_one_owner_and_turns_old_roles_into_user(client):
    from app.database import get_db
    from app.services.roles import migrate_roles

    h = admin(client)
    for name, role in (("a", "admin"), ("b", "broadcaster"), ("c", "viewer"), ("d", "owner"), ("e", "developer")):
        make_user(client, h, name, role, f"{name}@example.com")

    async def run():
        db = get_db()
        await migrate_roles(db)
        return {u["username"]: u["role"] async for u in db.users.find({})}

    roles = client.portal.call(run)
    assert sorted(v for v in roles.values() if v == "owner") == ["owner"]
    assert roles["devuser"] == "owner"
    assert {roles[n] for n in "abcde"} == {"user"}
=======
    assert client.get("/api/setup/status", headers={"cf-connecting-ip": "203.0.113.9"}).json() == {"needed": True, "allowed": False}
    ok = client.post("/api/setup", json={"username": "owner", "password": "first-owner-password"})
    assert ok.status_code == 201 and ok.json()["user"]["role"] == "owner"
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
