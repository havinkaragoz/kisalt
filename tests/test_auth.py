import jwt
import pytest
from sqlalchemy import select

from app.config import settings
from app.database import SessionLocal
from app.models import User
from tests.conftest import account


def test_password_is_hashed(user):
    user("ayse")
    with SessionLocal() as db:
        assert db.scalar(select(User.password_hash)).startswith("$argon2id$")


def test_login_sets_protected_cookie(client, user):
    user("ayse")
    response = client.post("/api/login", json=account("Ayse"))
    assert response.status_code == 200
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie
    assert client.get("/api/me").json() == {"username": "ayse"}


def test_wrong_password_and_unknown_user_look_the_same(client, user):
    user("ayse")
    wrong = client.post("/api/login", json=account("ayse", "yanlis-sifre"))
    unknown = client.post("/api/login", json=account("mehmet"))
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_sixth_login_attempt_is_blocked(client):
    codes = [client.post("/api/login", json=account("ayse")).status_code for _ in range(6)]
    assert codes == [401] * 5 + [429]


def test_username_cannot_be_taken_twice(client, user):
    user("ayse")
    assert client.post("/api/register", json=account("AYSE")).status_code == 409


@pytest.mark.parametrize(
    "data", [account("ayse", "kisa"), account("a"), account("' OR 1=1 --"), account("<b>x</b>")]
)
def test_invalid_input_is_rejected_without_echo(client, data):
    response = client.post("/api/register", json=data)
    assert response.status_code == 422
    assert data["password"] not in response.text


def test_logout_invalidates_copied_cookie(client, user):
    ayse = user("ayse")
    stolen = ayse.cookies["session"]
    assert ayse.post("/api/logout").status_code == 204
    client.cookies.set("session", stolen)
    assert client.get("/api/me").status_code == 401


def test_forged_tokens_are_rejected(client, user):
    user("ayse")
    claims = {"sub": "1", "ver": 0, "exp": 9999999999}
    for token in (
        jwt.encode(claims, "x" * 40, algorithm="HS256"),
        jwt.encode(claims, None, algorithm="none"),
        "bozuk",
    ):
        client.cookies.clear()
        client.cookies.set("session", token)
        assert client.get("/api/me").status_code == 401


def test_login_form_never_puts_password_in_url(client):
    # JavaScript yüklenmezse form GET ile gönderilip şifreyi adrese yazmamalı.
    assert 'method="post"' in client.get("/").text


@pytest.mark.parametrize("content_type", ["text/plain", "application/x-www-form-urlencoded"])
def test_cross_site_form_cannot_post(user, content_type):
    # Başka bir sitedeki HTML formu yalnızca bu türleri gönderebilir; API sadece JSON kabul eder.
    response = user("ayse").post(
        "/api/links",
        content='{"target_url": "https://example.com"}',
        headers={"Content-Type": content_type},
    )
    assert response.status_code == 422


@pytest.mark.parametrize("base_url, https", [("https://kisalt.test", True), ("http://10.0.0.5", False)])
def test_https_site_protects_cookie(client, monkeypatch, base_url, https):
    monkeypatch.setattr(settings, "base_url", base_url)
    response = client.post("/api/register", json=account("ayse"))
    assert ("secure" in response.headers["set-cookie"].lower()) is https
    assert ("strict-transport-security" in response.headers) is https
