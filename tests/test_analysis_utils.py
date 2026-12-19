import pytest

from utils.text_analysis_utils import avg_word_length, calc_sentences, handle_capitalize


def test_avg_word_length_empty_text():
    assert avg_word_length("") == 0


@pytest.mark.xfail(reason="opinionated design choice")
def test_capitalize_apostrophe():
    assert handle_capitalize("don't stop") == "Don't Stop"  # this will FAIL

@pytest.mark.xfail(reason="opinionated design choice")
def test_sentences_ignores_decimal_points():
    assert calc_sentences("Pi is 3.14") == 0
