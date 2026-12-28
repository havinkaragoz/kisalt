import pytest

URL = "https://example.com/uzun?id=1"


def add(client, url=URL):
    return client.post("/api/links", json={"target_url": url})


def test_shorten_redirect_and_count(client, user):
    ayse = user("ayse")
    code = add(ayse).json()["code"]
    first, second = client.get(f"/{code}"), client.get(f"/{code}")
    assert first.status_code == second.status_code == 307
    assert first.headers["location"] == second.headers["location"] == URL
    assert [first.headers["x-cache"], second.headers["x-cache"]] == ["MISS", "HIT"]
    assert ayse.get("/api/links").json()[0]["clicks"] == 2


def test_deleted_link_leaves_the_cache(client, user):
    ayse = user("ayse")
    link = add(ayse).json()
    client.get(f"/{link['code']}")
    assert ayse.delete(f"/api/links/{link['id']}").status_code == 204
    assert client.get(f"/{link['code']}").status_code == 404


def test_users_cannot_touch_each_others_links(user):
    ayse, mehmet = user("ayse"), user("mehmet")
    link = add(ayse).json()
    assert mehmet.get("/api/links").json() == []
    assert mehmet.delete(f"/api/links/{link['id']}").status_code == 404
    assert len(ayse.get("/api/links").json()) == 1


def test_api_needs_login(client):
    assert add(client).status_code == 401
    assert client.get("/api/links").status_code == 401
    assert client.delete("/api/links/1").status_code == 401


@pytest.mark.parametrize(
    "url",
    [
        "javascript:alert(1)",
        "data:text/html,x",
        "ftp://example.com",
        "https://banka.com@kotusite.com",
        "merhaba",
        "",
        "https://example.com/" + "a" * 2048,
    ],
)
def test_bad_url_is_rejected(user, url):
    assert add(user("ayse"), url).status_code == 422


@pytest.mark.parametrize("path", ["/", "/panel", "/yokboyle", "/api/me"])
def test_security_headers(client, path):
    headers = client.get(path).headers
    assert "default-src 'none'" in headers["content-security-policy"]
    assert "unsafe-inline" not in headers["content-security-policy"]
    assert headers["x-frame-options"] == "DENY"
    assert headers["x-content-type-options"] == "nosniff"
