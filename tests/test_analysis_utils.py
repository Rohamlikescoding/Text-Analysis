import pytest

from utils.text_analysis_utils import avg_word_length, calc_sentences, handle_capitalize


def test_avg_word_length_empty_text():
    assert avg_word_length("") == 0


@pytest.mark.parametrize(
    "text, expected",
    [
        ("don't", "Don't"),
        ("it's", "It's"),
        ('"hello" world', '"Hello" World'),
        ("'quoted words'", "'Quoted Words'"),
    ],
)
def test_capitalize(text, expected):
    assert handle_capitalize(text) == expected


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Wait... What?", 2),
        ("I waited... then left.", 1),
        ("Pi is 3.14.", 1),
        ("Really? Yes! Good.", 3),
        ("Dr. Smith arrived.", 1),
        ("Hello World", 0),
    ],
)
def test_sentences(text, expected):
    assert calc_sentences(text) == expected
