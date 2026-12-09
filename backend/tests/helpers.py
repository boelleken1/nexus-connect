from app.middleware.security import limiter

APP_UA = {"user-agent": "NexusConnectApp/test"}
BROWSER_UA = {"user-agent": "Mozilla/5.0 Chrome/120"}
OWNER_PASSWORD = "correct-horse-battery"
USER_PASSWORD = "alice-long-password"


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


def login_token(client, username, password, headers=None):
    limiter.clear()
    r = client.post("/api/auth/login", json={"username": username, "password": password}, headers=headers)
    assert r.status_code == 200, r.text
    return r.json()["accessToken"]


def admin(client):
    return bearer(login_token(client, "devuser", OWNER_PASSWORD))


def make_user(client, headers, username="alice", role="viewer", email="alice@example.com", password=USER_PASSWORD, confirm=None):
    limiter.clear()
    body = {"username": username, "password": password, "role": role}
    if email:
        body["email"] = email
    if confirm:
        body["confirmPassword"] = confirm
    r = client.post("/api/auth/users", headers=headers, json=body)
    assert r.status_code == 201, r.text
    return r.json()


def user_headers(client, username="alice", password=USER_PASSWORD):
    return bearer(login_token(client, username, password))
