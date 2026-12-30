from fastapi.testclient import TestClient
import pytest

from api.api import app

client = TestClient(app)

VALID_PASSWORD = "Abcd@123"


@pytest.fixture(autouse=True)
def fake_create_user(monkeypatch):
    """Safety net: no test in this file touches the real database."""
    monkeypatch.setattr("api.routers.auth.create_user", lambda *a, **kw: True)


def test_register_success():
    payload = {
        "username": "drako",
        "password": VALID_PASSWORD,
        "full_name": "potter",
    }
    result = client.post("/register", json=payload)

    assert result.status_code == 201
    assert result.json() == {"username": "drako", "full_name": "potter"}
    assert "password" not in result.json()


def test_register_username_taken(monkeypatch):
    monkeypatch.setattr("api.routers.auth.create_user", lambda *a, **kw: False)

    payload = {"username": "drako", "password": VALID_PASSWORD}
    result = client.post("/register", json=payload)

    assert result.status_code == 409
    assert result.json() == {"detail": "Username already taken"}


def test_register_weak_password(monkeypatch):
    payload = {"username": "drako", "password": "abcdefg"}
    result = client.post("/register", json=payload)

    assert result.status_code == 422
    assert result.json() == {
        "detail": "Enter strong password, 6 to 20 characters, with uppercase, lowercase, a digit, and one of @$#%"
    }


def test_register_bad_username():
    payload = {"username": "usernameislongerthanneeded", "password": "Abcd@123"}
    result = client.post("/register", json=payload)

    assert result.status_code == 422
    assert result.json() == {"detail": "Username must be between 3 and 20 characters"}


def test_password_is_hashed(monkeypatch):
    calls = []

    def fake_create_user(*args, **kwargs):
        calls.append((args, kwargs))
        return True

    monkeypatch.setattr("api.routers.auth.create_user", fake_create_user)
    monkeypatch.setattr("api.routers.auth.hash_password", lambda password: "hashed")

    payload = {"username": "drako", "password": VALID_PASSWORD}
    result = client.post("/register", json=payload)

    assert result.status_code == 201
    assert len(calls) == 1
    args, _ = calls[0]
    assert args == ("drako", "hashed", None)
    assert VALID_PASSWORD not in args


@pytest.mark.parametrize(
    "payload",
    [
        {"username": "ab", "password": VALID_PASSWORD},  # username too short (Pydantic)
        {"username": "drako", "password": "Ab@1"},  # password too short (Pydantic)
        {"username": "drako"},  # missing password
        {"password": VALID_PASSWORD},  # missing username
    ],
)
def test_register_schema_validation_errors(payload):
    result = client.post("/register", json=payload)

    assert result.status_code == 422
