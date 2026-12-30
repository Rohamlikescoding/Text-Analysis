from datetime import datetime
from unittest.mock import Mock

from fastapi.testclient import TestClient
import pytest


from api.api import app
from api.api_transform import apply_transform, run_actions
from api.schemas import UserPublic
from api.security import get_current_user

client = TestClient(app)

TEXT = "Hello World"


@pytest.fixture(autouse=True)
def add_history_mock(monkeypatch):
    """Replace add_history so tests never touch the real DB, and record calls."""
    mock = Mock()
    monkeypatch.setattr("api.api_transform.add_history", mock)
    return mock


@pytest.fixture(autouse=True)
def get_history_mock(monkeypatch):
    mock = Mock(return_value=[])
    monkeypatch.setattr("api.routers.analyze.get_history", mock)
    return mock


@pytest.fixture(autouse=True)
def clear_overrides():
    yield
    app.dependency_overrides.clear()


@pytest.mark.parametrize(
    "transform, expected",
    [
        ("uppercase", "HELLO WORLD"),
        ("lowercase", "hello world"),
        ("capitalize", "Hello World"),
    ],
)
def test_apply_transform(transform, expected):
    assert apply_transform(TEXT, transform) == expected


def test_run_actions_stats():
    out = run_actions(TEXT, None, "stats")
    assert out == {
        "result": {
            "text": "Hello World",
            "characters_without_space": 10,
            "characters_with_space": 11,
            "lines": 1,
            "sentences": 0,
            "avg_word_length": 5.0,
            "frequency": {"hello": 1, "world": 1},
            "top_word_frequency": {"hello": 1, "world": 1},
            "words": 2,
        }
    }


def test_run_actions_summary():
    out = run_actions(TEXT, None, "summary")
    assert out == {"summary": {"lines": 1, "sentences": 0, "avg_word_length": 5.0}}


def test_stats_are_computed_on_transformed_text():
    out = run_actions("Hi, there. Bye!", "clean-punctuation", "stats")
    assert out["transformed"] == "Hi there Bye"
    assert out["result"]["sentences"] == 0  # would be 2 on the original
    assert out["result"]["characters_with_space"] == 12


def test_no_actions_returns_empty_dict():
    assert run_actions(TEXT, None, None) == {}


def test_frequent_limits_top_words():
    out = run_actions("a a a b b c", None, "stats", frequent=2)
    assert out["result"]["top_word_frequency"] == {"a": 3, "b": 2}


def test_saves_original_text_to_history(add_history_mock):
    run_actions(TEXT, "uppercase", "stats", user="alice")
    add_history_mock.assert_called_once_with(TEXT, 2, 11, "alice")


def as_user(username: str):
    app.dependency_overrides[get_current_user] = lambda: UserPublic(
        username=username, full_name=username.title(), token_version=1
    )


def make_item(id: int, text: str) -> dict:
    return {
        "id": id,
        "raw_text": text,
        "word_count": len(text.split()),
        "character_count": len(text),
        "created_at": datetime(2026, 1, 1).isoformat(),
    }


def test_history_is_per_user(get_history_mock):
    store = {"alice": [make_item(1, "Hello World")], "bob": []}
    get_history_mock.side_effect = lambda username: store.get(username, [])

    as_user("alice")
    alice = client.get("/analyze/history")

    as_user("bob")
    bob = client.get("/analyze/history")

    assert alice.status_code == 200
    assert bob.status_code == 200
    assert [item["raw_text"] for item in alice.json()] == ["Hello World"]
    assert bob.json() == []
    get_history_mock.assert_any_call("alice")
    get_history_mock.assert_any_call("bob")
