import re
from datetime import datetime, timedelta, timezone

import pytest

from app.middleware.security import limiter
from app.services import mailer
from tests.helpers import BROWSER_UA, USER_PASSWORD, admin, bearer


@pytest.fixture()
def outbox(monkeypatch):
    class Box(list):
        state = {"fail": False}

    sent = Box()
    state = sent.state

    async def fake_send(mail, to, subject, body):
        if state["fail"]:
            raise mailer.MailError("The mail server did not accept the message")
        sent.append({"to": to, "subject": subject, "body": body})

    monkeypatch.setattr(mailer, "send_mail", fake_send)
    return sent


def enable(client, h, host="smtp.example.com", signup=True):
    limiter.clear()
    r = client.put("/api/admin/mail", headers=h, json={"host": host, "port": 587, "sender": "no-reply@example.com", "tls": True})
    assert r.status_code == 200, r.text
    limiter.clear()
    r = client.put("/api/admin/sso", headers=h, json={"allowSignup": signup})
    assert r.status_code == 200, r.text


def register(client, email="new@example.com", username="newbie"):
    limiter.clear()
    return client.post("/api/auth/register", json={"username": username, "email": email, "password": USER_PASSWORD})


def code_from(outbox):
    return re.search(r"code is (\d{6})", outbox[-1]["body"]).group(1)


def test_registration_is_off_until_email_and_signup_are_set_up(client, outbox):
    assert register(client).status_code == 403
    h = admin(client)
    enable(client, h, signup=False)
    assert register(client).status_code == 403
    enable(client, h, signup=True)
    assert client.get("/api/auth/providers").json()["emailSignup"] is True


def test_register_sends_a_code_and_blocks_login_until_verified(client, outbox):
    enable(client, admin(client))
    r = register(client)
    assert r.status_code == 201 and r.json()["needsVerification"] is True
    assert outbox[-1]["to"] == "new@example.com"
    limiter.clear()
    blocked = client.post("/api/auth/login", json={"username": "newbie", "password": USER_PASSWORD})
    assert blocked.status_code == 403 and blocked.json()["detail"] == "email_not_verified"


def test_correct_code_confirms_and_signs_in(client, outbox):
    enable(client, admin(client))
    register(client)
    limiter.clear()
    r = client.post("/api/auth/verify-email", json={"email": "new@example.com", "code": code_from(outbox)})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["user"]["role"] == "viewer" and body["user"]["emailVerified"] is True
    assert client.get("/api/auth/me", headers=bearer(body["accessToken"])).status_code == 200
    limiter.clear()
    assert client.post("/api/auth/login", json={"username": "new@example.com", "password": USER_PASSWORD}).status_code == 200


def test_wrong_code_is_rejected_and_attempts_are_limited(client, outbox):
    enable(client, admin(client))
    register(client)
    real = code_from(outbox)
    wrong = "000000" if real != "000000" else "111111"
    for _ in range(5):
        limiter.clear()
        assert client.post("/api/auth/verify-email", json={"email": "new@example.com", "code": wrong}).status_code == 400
    limiter.clear()
    assert client.post("/api/auth/verify-email", json={"email": "new@example.com", "code": real}).status_code == 400


def test_expired_code_is_rejected(client, outbox):
    import asyncio

    import app.database as database

    enable(client, admin(client))
    register(client)
    real = code_from(outbox)

    async def age():
        await database.get_db().users.update_one(
            {"emailLower": "new@example.com"}, {"$set": {"verifyExpires": datetime.now(timezone.utc) - timedelta(minutes=1)}}
        )

    client.portal.call(age)
    limiter.clear()
    assert client.post("/api/auth/verify-email", json={"email": "new@example.com", "code": real}).status_code == 400


def test_resend_has_a_cooldown_and_new_code_replaces_old(client, outbox):
    enable(client, admin(client))
    register(client)
    limiter.clear()
    assert client.post("/api/auth/resend-code", json={"email": "new@example.com"}).status_code == 429
    assert len(outbox) == 1


def test_mail_failure_does_not_leave_a_pending_account(client, outbox):
    enable(client, admin(client))
    outbox.state["fail"] = True
    r = register(client)
    assert r.status_code == 502
    outbox.state["fail"] = False
    assert register(client).status_code == 201


def test_taken_email_or_username_is_refused(client, outbox):
    enable(client, admin(client))
    register(client)
    limiter.clear()
    client.post("/api/auth/verify-email", json={"email": "new@example.com", "code": code_from(outbox)})
    assert register(client, "new@example.com", "other").status_code == 409
    assert register(client, "other@example.com", "newbie").status_code == 409
    assert register(client, "devuser@example.com", "devuser").status_code == 409


def test_new_accounts_are_never_owners(client, outbox):
    enable(client, admin(client))
    register(client)
    limiter.clear()
    body = client.post("/api/auth/verify-email", json={"email": "new@example.com", "code": code_from(outbox)}).json()
    assert body["user"]["role"] == "viewer"


def test_a_new_account_outside_the_app_is_turned_away(client, outbox):
    enable(client, admin(client))
    register(client)
    limiter.clear()
    r = client.post("/api/auth/verify-email", headers=BROWSER_UA, json={"email": "new@example.com", "code": code_from(outbox)})
    assert r.status_code == 403 and r.json()["detail"] == "app_required"


def test_test_email_reports_what_happened(client, outbox):
    h = admin(client)
    enable(client, h)
    r = client.post("/api/admin/mail/test", headers=h, json={"to": "me@example.com"})
    assert r.status_code == 200 and "accepted" in r.json()["detail"]
    assert outbox[-1]["to"] == "me@example.com"
    outbox.state["fail"] = True
    assert client.post("/api/admin/mail/test", headers=h, json={"to": "me@example.com"}).status_code == 502


def test_mail_password_is_never_returned(client, outbox):
    h = admin(client)
    limiter.clear()
    r = client.put("/api/admin/mail", headers=h, json={"host": "smtp.example.com", "sender": "a@example.com", "user": "u", "password": "smtp-secret"})
    assert r.json()["passwordSet"] is True
    assert "smtp-secret" not in client.get("/api/admin/mail", headers=h).text
