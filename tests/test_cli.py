from unittest.mock import Mock

import pytest
from click.testing import CliRunner

from cli.cli_handler import cli

MODULE = "cli.cli_handler"


@pytest.fixture
def mocks(monkeypatch):
    fakes = {
        "calculate": Mock(return_value={"top_word_frequency": {"a": 1}}),
        "handle_summary": Mock(return_value={"summary": "ok"}),
        "text_transform": Mock(
            side_effect=lambda text, *flags: "CHANGED" if any(flags) else text
        ),
        "handle_user_input": Mock(return_value={"text": "typed"}),
    }
    for name, fake in fakes.items():
        monkeypatch.setattr(f"{MODULE}.{name}", fake)
    return fakes


@pytest.fixture
def path(tmp_path):
    file = tmp_path / "in.txt"
    file.write_text("hello", encoding="utf-8")
    return str(file)


def run(*args):
    return CliRunner().invoke(cli, list(args))


def test_no_arguments_starts_interactive_mode(mocks):
    assert run().exit_code == 0
    mocks["handle_user_input"].assert_called_once_with()


@pytest.mark.parametrize(
    "flags",
    [
        ["--uppercase"],
        ["--lowercase"],
        ["--capitalize"],
        ["--clean-punctuation"],
        ["--stats"],
        ["--summary"],
        ["--top-words", "5"],
    ],
)
def test_flag_without_file_fails(mocks, flags):
    assert run(*flags).exit_code == 2
    mocks["handle_user_input"].assert_not_called()


@pytest.mark.parametrize(
    "flags",
    [
        ["--uppercase", "--lowercase"],
        ["--uppercase", "--capitalize"],
        ["--lowercase", "--capitalize"],
        ["--stats", "--summary"],
        ["--summary", "--top-words", "3"],
        ["--top-words", "0"],
        ["--top-words", "-1"],
        ["--top-words", "abc"],
    ],
)
def test_invalid_options_fail(mocks, path, flags):
    assert run(path, *flags).exit_code == 2


@pytest.mark.parametrize("bad", ["missing.txt", "."])
def test_bad_path_fails(mocks, bad):
    assert run(bad).exit_code == 2


def test_undecodable_file_exits_1(mocks, tmp_path):
    file = tmp_path / "bad.txt"
    file.write_bytes(b"\xff\xfe\xfa")
    result = run(str(file))
    assert result.exit_code == 1
    assert "Can't read" in result.output


def test_top_words_alone(mocks, path):
    assert run(path, "--top-words", "3").exit_code == 0
    mocks["calculate"].assert_called_once_with("hello", 3)


@pytest.mark.parametrize("flags, n", [([], 5), (["--top-words", "2"], 2)])
def test_stats_top_words(mocks, path, flags, n):
    assert run(path, "--stats", *flags).exit_code == 0
    mocks["calculate"].assert_called_once_with("hello", n)


@pytest.mark.parametrize(
    "action, func",
    [
        (["--stats"], "calculate"),
        (["--summary"], "handle_summary"),
        (["--top-words", "3"], "calculate"),
    ],
)
@pytest.mark.parametrize(
    "transform", ["--uppercase", "--lowercase", "--capitalize", "--clean-punctuation"]
)
def test_transform_applies_before_action(mocks, path, transform, action, func):
    assert run(path, transform, *action).exit_code == 0
    mocks["text_transform"].assert_called_once()
    assert mocks[func].call_args.args[0] == "CHANGED"


def test_file_without_flags_prints_text(mocks, path):
    result = run(path)
    assert result.exit_code == 0
    assert "hello" in result.output


def test_summary_output(path):
    result = run(path, "--summary")
    assert result.exit_code == 0
    assert result.output.splitlines() == [
        "lines",
        "1",
        "sentences",
        "0",
        "avg_word_length",
        "5.0",
    ]


def test_top_words_output(path):
    result = run(path, "--top-words", "1")
    assert result.exit_code == 0
    assert result.output.splitlines() == ["stats", "{'hello': 1}"]
