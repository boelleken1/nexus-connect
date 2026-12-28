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


<<<<<<< HEAD
def make_user(client, headers=None, username="alice", role="user", email="alice@example.com", password=USER_PASSWORD, confirm=None):
=======
def make_user(client, headers=None, username="alice", role="viewer", email="alice@example.com", password=USER_PASSWORD, confirm=None):
>>>>>>> 1754911252f11bc39fafba412bffee7355bc712d
    limiter.clear()

    async def create():
        from datetime import datetime, timezone

        from app.database import get_db
        from app.utils.security import hash_password

        doc = {
            "username": username,
            "usernameLower": username.lower(),
            "passwordHash": await hash_password(password),
            "hasPassword": True,
            "identities": [],
            "role": role,
            "disabled": False,
            "emailVerified": True,
            "createdAt": datetime.now(timezone.utc),
            "lastLoginAt": None,
        }
        if email:
            doc.update(email=email, emailLower=email.lower())
        res = await get_db().users.insert_one(doc)
        return str(res.inserted_id)

    uid = client.portal.call(create)
    return {"id": uid, "username": username, "role": role, "email": email}


def user_headers(client, username="alice", password=USER_PASSWORD):
    return bearer(login_token(client, username, password))
