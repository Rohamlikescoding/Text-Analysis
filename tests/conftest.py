import os

os.environ["AUTH_RATE_LIMIT"] = "3/minute"
os.environ["ANALYZE_RATE_LIMIT"] = "3/minute"

from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from api.api import app
from api.limiter import limiter
from api.security import get_current_user


def pytest_addoption(parser):
    parser.addoption(
        "--require-db",
        action="store_true",
        help="Fail instead of skip if the test database is unavailable",
    )


@pytest.fixture(autouse=True)
def reset_limiter():
    limiter.reset()
    yield
    limiter.reset()


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def logged_in():
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(
        username="testuser", full_name="Test User"
    )
    yield
    app.dependency_overrides.clear()
