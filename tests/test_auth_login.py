from fastapi.testclient import TestClient

from api.api import app
from api.routers.auth import LoginOut, UserOut
from api.schemas import UserPublic

client = TestClient(app)


def test_missing_pass():
    bad_payload = {"username": "harry"}
    result = client.post("/login", json=bad_payload)
    assert result.status_code == 422


def test_login_fail(monkeypatch):
    monkeypatch.setattr(
        "api.routers.auth.authenticate_user",
        lambda username, password: None,
    )

    bad_payload = {"username": "harry", "password": "wrong"}
    result = client.post("/login", json=bad_payload)
    assert result.status_code == 401
    assert result.json() == {"detail": "Invalid credentials"}
    assert result.cookies.get("access_token") is None


def test_login_success(monkeypatch):
    monkeypatch.setattr(
        "api.routers.auth.authenticate_user",
        lambda username, password: UserPublic(
            username="drako",
            full_name="potter",
            token_version=1,
        ),
    )
    monkeypatch.setattr(
        "api.routers.auth.create_access_token", lambda data: "okay_token"
    )

    good_payload = {"username": "drako", "password": "right"}
    result = client.post("/login", json=good_payload)

    assert result.status_code == 200
    assert result.json() == LoginOut(
        message="login successful",
        user=UserOut(username="drako", full_name="potter"),
    ).model_dump(mode="json")
    assert result.cookies.get("access_token") == "okay_token"



