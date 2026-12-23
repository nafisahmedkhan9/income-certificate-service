from datetime import timedelta

import jwt
import pytest
from pydantic import ValidationError
from sqlalchemy import text

from app.api.deps import SESSION_COOKIE
from app.main import create_app
from app.security.throttle import LoginThrottle
from app.utils.time import utc_now
from tests.conftest import make_client, make_settings


def attempt(client, email="clerk@sevasetu.demo", password="wrong"):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def deactivate(client, email):
    with client.app.state.database.write_session() as db:
        db.execute(text("UPDATE users SET is_active = 0 WHERE email = :e"), {"e": email})
        db.commit()


@pytest.mark.parametrize("role", ["clerk", "reviewer", "officer"])
def test_each_demo_account_can_log_in(client, login, role):
    user = login(role).json()
    assert user["role"] == role
    assert "password_hash" not in user
    assert client.get("/api/auth/me").json() == user


def test_email_ignores_case_and_spaces(client):
    assert attempt(client, " CLERK@sevasetu.demo ", "Demo@12345").status_code == 200


def test_session_cookie_is_protected(login):
    cookie = login("clerk").headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie and "max-age=3600" in cookie
    assert "secure" not in cookie


def test_cookie_is_secure_in_production(tmp_path):
    app = create_app(make_settings(tmp_path, environment="production"))
    with make_client(app, base_url="https://testserver") as client:
        response = attempt(client, password="Demo@12345")
        assert "secure" in response.headers["set-cookie"].lower()


def test_wrong_password_unknown_and_inactive_accounts_look_the_same(client):
    deactivate(client, "reviewer@sevasetu.demo")
    responses = [
        attempt(client),
        attempt(client, "nobody@sevasetu.demo"),
        attempt(client, "reviewer@sevasetu.demo", "Demo@12345"),
    ]
    assert {r.status_code for r in responses} == {401}
    assert len({r.text for r in responses}) == 1
    assert responses[0].json()["code"] == "INVALID_CREDENTIALS"
    assert all("set-cookie" not in r.headers for r in responses)


def test_deactivation_ends_an_existing_session(client, login):
    login("clerk")
    deactivate(client, "clerk@sevasetu.demo")
    assert client.get("/api/auth/me").status_code == 401


def test_logout(client, login):
    login("clerk")
    assert client.post("/api/auth/logout").status_code == 204
    response = client.get("/api/auth/me")
    assert response.status_code == 401
    assert response.json()["code"] == "NOT_AUTHENTICATED"


def _token(secret="s" * 40, algorithm="HS256", **changes):
    now = utc_now()
    claims = {"sub": "1", "iat": now, "exp": now + timedelta(minutes=5)} | changes
    claims = {k: v for k, v in claims.items() if v is not None}
    return jwt.encode(claims, secret, algorithm=algorithm)


def test_valid_token_control(client):
    client.cookies.set(SESSION_COOKIE, _token())
    assert client.get("/api/auth/me").status_code == 200


@pytest.mark.parametrize(
    "token",
    [
        _token(exp=utc_now() - timedelta(seconds=5)),
        _token(exp=None),
        _token(secret="another-secret-" + "z" * 40),
        _token(secret="", algorithm="none"),
        _token(sub="999"),
        _token(sub="abc"),
        "garbage",
    ],
    ids=["expired", "no-expiry", "wrong-key", "unsigned", "unknown-user", "bad-subject", "garbage"],
)
def test_invalid_tokens_are_refused(client, token):
    client.cookies.set(SESSION_COOKIE, token)
    assert client.get("/api/auth/me").status_code == 401


def test_repeated_failures_are_throttled_per_account(client):
    for _ in range(10):
        assert attempt(client).status_code == 401
    blocked = attempt(client, password="Demo@12345")
    assert blocked.status_code == 429
    assert blocked.json()["code"] == "TOO_MANY_ATTEMPTS"
    assert int(blocked.headers["retry-after"]) > 0
    assert attempt(client, "officer@sevasetu.demo", "Demo@12345").status_code == 200


def test_throttle_window_expires_and_success_resets():
    now = 0.0
    throttle = LoginThrottle(max_failures=2, window_seconds=60, clock=lambda: now)
    throttle.record_failure("a")
    throttle.record_failure("a")
    assert throttle.retry_after("a") == 60
    now = 61
    assert throttle.retry_after("a") == 0
    throttle.record_failure("a")
    throttle.reset("a")
    throttle.record_failure("a")
    assert throttle.retry_after("a") == 0


def test_requests_from_other_websites_are_refused(client, login):
    body = {"email": "clerk@sevasetu.demo", "password": "Demo@12345"}
    evil = client.post("/api/auth/login", json=body, headers={"Origin": "https://evil.example"})
    assert evil.status_code == 403
    assert evil.json()["code"] == "ORIGIN_NOT_ALLOWED"
    del client.headers["Origin"]
    assert client.post("/api/auth/login", json=body).status_code == 403
    same = client.post("/api/auth/login", json=body, headers={"Origin": "http://testserver"})
    assert same.status_code == 200  # the Swagger page


def test_unsafe_configuration_is_refused(tmp_path):
    with pytest.raises(ValidationError):
        make_settings(tmp_path, environment="production", jwt_secret="")
    with pytest.raises(ValidationError):
        make_settings(tmp_path, jwt_secret="short")
    with pytest.raises(ValidationError):
        make_settings(tmp_path, allowed_origins="*")
