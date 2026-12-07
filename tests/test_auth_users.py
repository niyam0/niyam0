"""Auth + users flow against the in-memory test DB."""

from unittest.mock import patch


def _register(client, email="a@example.com", password="password123"):
    with patch("app.controllers.auth_controller.dispatch_celery_task") as d:
        r = client.post("/api/v1/auth/register", json={"email": email, "password": password, "name": "A"})
    return r, d


def test_register_login_me(client):
    r, dispatch = _register(client)
    assert r.status_code == 201, r.text
    assert dispatch.called
    assert "password_digest" not in r.json()["data"]["user"]
    r = client.post("/api/v1/auth/login", json={"email": "a@example.com", "password": "password123"})
    assert r.status_code == 200
    token = r.json()["data"]["access_token"]
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200 and me.json()["data"]["email"] == "a@example.com"


def test_duplicate_and_bad_login(client):
    _register(client)
    assert _register(client)[0].status_code == 422
    r = client.post("/api/v1/auth/login", json={"email": "a@example.com", "password": "wrong"})
    assert r.status_code == 401


def test_requires_auth_and_admin(client):
    assert client.get("/api/v1/users").status_code == 401
    r, _ = _register(client)
    token = r.json()["data"]["access_token"]
    assert client.get("/api/v1/users", headers={"Authorization": f"Bearer {token}"}).status_code == 403
    uid = r.json()["data"]["user"]["id"]
    assert client.get(f"/api/v1/users/{uid}", headers={"Authorization": f"Bearer {token}"}).status_code == 200


def test_refresh(client):
    r, _ = _register(client)
    rt = r.json()["data"]["refresh_token"]
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": rt}).status_code == 200
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": "junk"}).status_code == 401
