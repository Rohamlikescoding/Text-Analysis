from unittest.mock import Mock

import pytest

from api.api_transform import apply_transform, run_actions

TEXT = "Hello World"


@pytest.fixture(autouse=True)
def add_history_mock(monkeypatch):
    """Replace add_history so tests never touch the real DB, and record calls."""
    mock = Mock()
    monkeypatch.setattr("api.api_transform.add_history", mock)
    return mock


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
