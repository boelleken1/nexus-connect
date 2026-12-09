from urllib.parse import parse_qs, urlsplit

import pytest

from app.middleware.security import limiter
from app.utils import microsoft
from app.utils.oidc import Identity
from tests.helpers import admin, bearer, make_user

REDIRECT = "http://127.0.0.1:8080/auth/microsoft"


def configure(client, headers, **extra):
    body = {
        "allowSignup": False,
        "microsoftClientId": "11111111-2222-3333-4444-555555555555",
        "microsoftClientSecret": "ms-secret-value",
        "microsoftRedirectUri": REDIRECT,
    }
    body.update(extra)
    limiter.clear()
    r = client.put("/api/admin/sso", headers=headers, json=body)
    assert r.status_code == 200, r.text
    return r.json()


@pytest.fixture()
def fake_ms(monkeypatch):
    state = {"id": "ms-1", "email": "alice@example.com", "verified": True, "fail": False}

    async def fake_identity(code, client_id, client_secret, redirect_uri):
        assert client_secret == "ms-secret-value"
        if state["fail"]:
            raise microsoft.MicrosoftError("Microsoft refused the sign-in. Try again")
        return Identity("microsoft", state["id"], state["email"], state["verified"], None, "Alice")

    monkeypatch.setattr(microsoft, "fetch_identity", fake_identity)
    return state


def start(client, purpose="login"):
    limiter.clear()
    r = client.post("/api/auth/oauth/microsoft/start", json={"purpose": purpose})
    assert r.status_code == 200, r.text
    url = r.json()["url"]
    return parse_qs(urlsplit(url).query)["state"][0], url


def callback(client, state, path="login", headers=None):
    limiter.clear()
    return client.post(f"/api/auth/oauth/microsoft/{path}", headers=headers, json={"code": "abcdefgh1234", "state": state})


def test_hidden_until_configured_and_apple_is_gone(client):
    providers = client.get("/api/auth/providers").json()
    assert providers["microsoft"] is None
    assert "apple" not in providers
    limiter.clear()
    assert client.post("/api/auth/oauth/microsoft/start", json={}).status_code == 404
    limiter.clear()
    assert client.post("/api/auth/sso/nonce", json={"provider": "apple"}).status_code == 422


def test_start_url_points_at_microsoft_without_the_secret(client):
    h = admin(client)
    view = configure(client, h)
    assert view["microsoftSecretSet"] is True and "microsoftClientSecret" not in view
    state, url = start(client)
    parts = urlsplit(url)
    query = parse_qs(parts.query)
    assert parts.netloc == "login.microsoftonline.com"
    assert parts.path == "/common/oauth2/v2.0/authorize"
    assert query["client_id"] == ["11111111-2222-3333-4444-555555555555"]
    assert query["response_type"] == ["code"]
    assert query["scope"] == ["openid profile email User.Read"]
    assert query["redirect_uri"] == [REDIRECT]
    assert "ms-secret-value" not in url and len(state) >= 32


def test_login_links_to_existing_account_by_verified_email(client, fake_ms):
    h = admin(client)
    make_user(client, h)
    configure(client, h)
    state, _ = start(client)
    r = callback(client, state)
    assert r.status_code == 200, r.text
    assert r.json()["user"]["username"] == "alice" and r.json()["user"]["providers"] == ["microsoft"]
    assert client.get("/api/auth/me", headers=bearer(r.json()["accessToken"])).status_code == 200


def test_work_or_school_email_is_never_trusted(client, fake_ms):
    h = admin(client)
    make_user(client, h)
    configure(client, h, allowSignup=True)
    fake_ms["verified"] = False
    state, _ = start(client)
    r = callback(client, state)
    assert r.status_code == 403
    assert "No Nexus Connect account" in r.json()["detail"]


def test_signup_creates_a_viewer_never_an_owner(client, fake_ms):
    h = admin(client)
    configure(client, h, allowSignup=True)
    fake_ms["email"] = "fresh@example.com"
    state, _ = start(client)
    r = callback(client, state)
    assert r.status_code == 200 and r.json()["user"]["role"] == "viewer"


def test_state_is_single_use_and_failures_surface(client, fake_ms):
    h = admin(client)
    make_user(client, h)
    configure(client, h)
    state, _ = start(client)
    assert callback(client, state).status_code == 200
    assert callback(client, state).status_code == 401
    fake_ms["fail"] = True
    state2, _ = start(client)
    assert callback(client, state2).status_code == 401


def test_link_and_unlink_from_settings(client, fake_ms):
    h = admin(client)
    configure(client, h)
    state, _ = start(client, "link")
    r = callback(client, state, "link", headers=h)
    assert r.status_code == 200 and r.json()["providers"] == ["microsoft"]
    limiter.clear()
    gone = client.delete("/api/auth/sso/microsoft", headers=h)
    assert gone.status_code == 200 and gone.json()["providers"] == []


def test_personal_account_claims_are_decoded():
    import base64
    import json

    def part(obj):
        return base64.urlsafe_b64encode(json.dumps(obj).encode()).decode().rstrip("=")

    token = f"{part({'alg': 'none'})}.{part({'sub': 'abc', 'tid': microsoft.PERSONAL_TENANT, 'email': 'x@outlook.com'})}.sig"
    claims = microsoft.id_token_claims(token)
    assert claims["sub"] == "abc" and claims["tid"] == microsoft.PERSONAL_TENANT
    with pytest.raises(microsoft.MicrosoftError):
        microsoft.id_token_claims("not-a-token")
