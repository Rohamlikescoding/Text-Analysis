from fastapi.testclient import TestClient

from api.api import app
from api.schemas import UserPublic
from api.routers.auth import get_optional_user

client = TestClient(app)


def test_logout(monkeypatch):
    app.dependency_overrides[get_optional_user] = lambda: UserPublic(
        username="drako", full_name="potter", token_version=1
    )
    try:
        called = []
        monkeypatch.setattr(
            "api.routers.auth.increment_token_version",
            lambda username: called.append(username) or True,
        )

        client.cookies.set("access_token", "dummy")
        logout_result = client.post("/logout")
        assert logout_result.status_code == 204
        assert called == ["drako"]
        assert "access_token" in logout_result.headers.get("set-cookie", "")
    finally:
        app.dependency_overrides.clear()
