import importlib

import pytest

from api import config

@pytest.fixture(autouse=True)
def reset_config(monkeypatch):
    monkeypatch.setattr("dotenv.load_dotenv", lambda *args, **kwargs: False)
    yield
    monkeypatch.undo()
    importlib.reload(config)

def test_default_rate(monkeypatch):
    monkeypatch.delenv("ANALYZE_RATE_LIMIT", raising=False)
    monkeypatch.delenv("AUTH_RATE_LIMIT", raising=False)

    importlib.reload(config)
    assert config.ANALYZE_RATE_LIMIT == "10/minute"
    assert config.AUTH_RATE_LIMIT == "5/minute"

def test_custom_rate(monkeypatch):
    monkeypatch.setenv("ANALYZE_RATE_LIMIT", "20/minute")
    monkeypatch.setenv("AUTH_RATE_LIMIT", "10/minute")

    importlib.reload(config)
    assert config.ANALYZE_RATE_LIMIT == "20/minute"
    assert config.AUTH_RATE_LIMIT == "10/minute"