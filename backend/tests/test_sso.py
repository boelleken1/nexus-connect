import time

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

from app.config import get_settings
from app.middleware.security import limiter
from app.utils import oidc

DEV_PASSWORD = "correct-horse-battery"
GOOGLE = "test-google-client"
APPLE = "test.apple.client"

KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
OTHER_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)


def jwk(key, kid):
    data = jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key(), as_dict=True)
    data.update(kid=kid, use="sig", alg="RS256")
    return data


JWKS = {"keys": [jwk(KEY, "kid-1")]}


@pytest.fixture(autouse=True)
def provider_keys(monkeypatch):
    async def fake(url):
        return JWKS

    oidc.clear_cache()
    monkeypatch.setattr(oidc, "fetch_jwks", fake)
    yield
    oidc.clear_cache()


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


def admin(client):
    limiter.clear()
    r = client.post("/api/auth/login", json={"username": "devuser", "password": DEV_PASSWORD})
    return bearer(r.json()["accessToken"])


def make_user(client, headers, username="alice", email="alice@example.com", role="viewer"):
    r = client.post(
        "/api/auth/users",
        headers=headers,
        json={"username": username, "password": "alice-long-password", "email": email, "role": role},
    )
    assert r.status_code == 201, r.text
    return r.json()


def id_token(provider="google", sub="g-1", email="alice@example.com", verified=True, nonce="", key=KEY, kid="kid-1", aud=None, iss=None, exp=300):
    now = int(time.time())
    claims = {
        "iss": iss or ("https://accounts.google.com" if provider == "google" else "https://appleid.apple.com"),
        "aud": aud or (GOOGLE if provider == "google" else APPLE),
        "sub": sub,
        "iat": now,
        "exp": now + exp,
        "nonce": nonce,
        "email": email,
        "email_verified": verified,
    }
    return jwt.encode(claims, key, algorithm="RS256", headers={"kid": kid})


def get_nonce(client, provider="google"):
    limiter.clear()
    r = client.post("/api/auth/sso/nonce", json={"provider": provider})
    assert r.status_code == 200, r.text
    return r.json()["nonce"]


def sso(client, provider="google", headers=None, path="login", **kwargs):
    nonce = kwargs.pop("nonce", None) or get_nonce(client, provider)
    token = kwargs.pop("token", None) or id_token(provider, nonce=nonce, **kwargs)
    limiter.clear()
    return client.post(f"/api/auth/sso/{path}", headers=headers, json={"provider": provider, "idToken": token, "nonce": nonce})


def test_providers_lists_configured(client):
    data = client.get("/api/auth/providers").json()
    assert data["email"] is True
    assert data["google"] == {"clientId": GOOGLE}
    assert data["apple"]["clientId"] == APPLE
    assert data["apple"]["redirectUri"].startswith("https://")
    assert data["signup"] is False


def test_email_sign_in_works_and_is_case_insensitive(client):
    h = admin(client)
    make_user(client, h, email="Alice@Example.com")
    limiter.clear()
    r = client.post("/api/auth/login", json={"username": "ALICE@example.COM", "password": "alice-long-password"})
    assert r.status_code == 200
    assert r.json()["user"]["email"] == "Alice@Example.com"
    assert "emailLower" not in r.json()["user"]
    limiter.clear()
    bad = client.post("/api/auth/login", json={"username": "alice@example.com", "password": "wrong-password-here"})
    assert bad.status_code == 401


def test_duplicate_email_rejected(client):
    h = admin(client)
    make_user(client, h)
    r = client.post(
        "/api/auth/users", headers=h, json={"username": "bob", "password": "bob-long-password1", "email": "ALICE@example.com"}
    )
    assert r.status_code == 409


def test_invalid_email_rejected(client):
    h = admin(client)
    r = client.post("/api/auth/users", headers=h, json={"username": "bob", "password": "bob-long-password1", "email": "nope"})
    assert r.status_code == 422


@pytest.mark.parametrize("provider,sub", [("google", "g-1"), ("apple", "a-1")])
def test_sso_links_by_verified_email_then_by_subject(client, provider, sub):
    h = admin(client)
    make_user(client, h)
    r = sso(client, provider, sub=sub)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["user"]["username"] == "alice"
    assert body["user"]["providers"] == [provider]
    assert client.get("/api/auth/me", headers=bearer(body["accessToken"])).status_code == 200
    h2 = admin(client)
    client.patch(f"/api/auth/users/{body['user']['id']}", headers=h2, json={"email": "changed@example.com"})
    again = sso(client, provider, sub=sub, email="changed@example.com")
    assert again.status_code == 200
    assert again.json()["user"]["username"] == "alice"


def test_sso_unknown_account_refused_by_default(client):
    r = sso(client, sub="stranger", email="stranger@example.com")
    assert r.status_code == 403
    assert "Ask an admin" in r.json()["detail"]


def test_sso_unverified_email_does_not_link(client):
    h = admin(client)
    make_user(client, h)
    r = sso(client, verified=False)
    assert r.status_code == 403


def test_sso_signup_creates_viewer_without_access(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "sso_allow_signup", True)
    r = sso(client, sub="new-1", email="newbie@example.com")
    assert r.status_code == 200
    user = r.json()["user"]
    assert user["role"] == "viewer" and user["serverIds"] == [] and user["hasPassword"] is False
    limiter.clear()
    pw = client.post("/api/auth/login", json={"username": "newbie@example.com", "password": "anything-at-all-12"})
    assert pw.status_code == 401


def test_sso_disabled_user_refused(client):
    h = admin(client)
    u = make_user(client, h)
    client.patch(f"/api/auth/users/{u['id']}", headers=h, json={"disabled": True})
    assert sso(client).status_code == 403


def test_nonce_is_single_use(client):
    h = admin(client)
    make_user(client, h)
    nonce = get_nonce(client)
    token = id_token(nonce=nonce)
    first = sso(client, nonce=nonce, token=token)
    assert first.status_code == 200
    replay = sso(client, nonce=nonce, token=token)
    assert replay.status_code == 401


def test_nonce_in_token_must_match(client):
    h = admin(client)
    make_user(client, h)
    nonce = get_nonce(client)
    r = sso(client, nonce=nonce, token=id_token(nonce="x" * 40))
    assert r.status_code == 401


def test_made_up_nonce_rejected(client):
    h = admin(client)
    make_user(client, h)
    forged = "f" * 43
    r = sso(client, nonce=forged, token=id_token(nonce=forged))
    assert r.status_code == 401


@pytest.mark.parametrize(
    "overrides",
    [
        {"key": OTHER_KEY},
        {"kid": "unknown"},
        {"aud": "someone-elses-client"},
        {"iss": "https://evil.example"},
        {"exp": -600},
    ],
)
def test_bad_tokens_rejected(client, overrides):
    h = admin(client)
    make_user(client, h)
    r = sso(client, **overrides)
    assert r.status_code == 401


def test_wrong_provider_token_rejected(client):
    h = admin(client)
    make_user(client, h)
    nonce = get_nonce(client, "google")
    token = id_token("apple", nonce=nonce)
    r = sso(client, "google", nonce=nonce, token=token)
    assert r.status_code == 401


def test_unsigned_alg_none_rejected(client):
    h = admin(client)
    make_user(client, h)
    nonce = get_nonce(client)
    forged = jwt.encode({"iss": "https://accounts.google.com", "aud": GOOGLE, "sub": "g-1", "iat": 1, "exp": 9999999999, "nonce": nonce}, None, algorithm="none")
    assert sso(client, nonce=nonce, token=forged).status_code == 401


def test_provider_unreachable_is_clean_error(client, monkeypatch):
    async def down(url):
        raise OSError("offline")

    oidc.clear_cache()
    monkeypatch.setattr(oidc, "fetch_jwks", down)
    h = admin(client)
    make_user(client, h)
    assert sso(client).status_code == 401


def test_same_email_with_different_google_subject_is_refused(client):
    h = admin(client)
    make_user(client, h)
    assert sso(client, sub="g-1").status_code == 200
    other = sso(client, sub="g-2")
    assert other.status_code == 403


def test_sso_not_configured(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "google_client_id", None)
    limiter.clear()
    assert client.post("/api/auth/sso/nonce", json={"provider": "google"}).status_code == 404


def test_link_and_unlink_from_settings(client):
    h = admin(client)
    make_user(client, h, username="carol", email="carol@example.com")
    limiter.clear()
    login = client.post("/api/auth/login", json={"username": "carol", "password": "alice-long-password"})
    ch = bearer(login.json()["accessToken"])
    linked = sso(client, headers=ch, path="link", sub="g-carol", email="other-address@example.com")
    assert linked.status_code == 200
    assert linked.json()["providers"] == ["google"]
    dup = sso(client, headers=ch, path="link", sub="g-carol2")
    assert dup.status_code == 409
    via = sso(client, sub="g-carol", email="whatever@example.com")
    assert via.status_code == 200 and via.json()["user"]["username"] == "carol"
    gone = client.delete("/api/auth/sso/google", headers=ch)
    assert gone.status_code == 200 and gone.json()["providers"] == []


def test_link_rejects_identity_owned_by_someone_else(client):
    h = admin(client)
    make_user(client, h, username="carol", email="carol@example.com")
    make_user(client, h, username="dave", email="dave@example.com")
    assert sso(client, sub="g-shared", email="carol@example.com").status_code == 200
    limiter.clear()
    login = client.post("/api/auth/login", json={"username": "dave", "password": "alice-long-password"})
    r = sso(client, headers=bearer(login.json()["accessToken"]), path="link", sub="g-shared")
    assert r.status_code == 409


def test_sso_only_user_cannot_unlink_last_method(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "sso_allow_signup", True)
    r = sso(client, sub="solo", email="solo@example.com")
    ch = bearer(r.json()["accessToken"])
    assert client.delete("/api/auth/sso/google", headers=ch).status_code == 400


def test_sso_login_is_rate_limited(client):
    limiter.clear()
    codes = [client.post("/api/auth/sso/nonce", json={"provider": "google"}).status_code for _ in range(12)]
    assert codes[:10] == [200] * 10
    assert 429 in codes[10:]
    limiter.clear()


def test_sso_failures_are_audited(client, monkeypatch):
    import app.api.auth as auth_api

    seen = []

    async def capture(db, actor, action, *args, **kwargs):
        seen.append(action)

    monkeypatch.setattr(auth_api, "audit", capture)
    sso(client, aud="wrong")
    assert "auth.sso_failed" in seen
