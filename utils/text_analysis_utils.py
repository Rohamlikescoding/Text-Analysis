from collections import Counter
import re


def get_words(text):
    return re.findall(r"\w+(?:['’.]\w+)*", text.lower())


def calc_words(text):
    return len(get_words(text))


def avg_word_length(text):
    words = get_words(text)
    return round(sum(map(len, words)) / len(words), 2) if words else 0


def calc_character(text):
    characters = len(re.sub(r"\s", "", text))
    return characters


def calc_lines(text):
    lines = text.splitlines()
    return len(lines)


ABBREVIATIONS = r"\b(?:dr|mr|mrs|ms|prof|sr|jr|st|vs|etc|e\.g|i\.e)\."


def calc_sentences(text):
    text = re.sub(
        ABBREVIATIONS, lambda m: m.group().replace(".", ""), text, flags=re.IGNORECASE
    )
    text = re.sub(r"(?:\.{3,}|…)(?=\s+[a-z])", "", text)
    return len(re.findall(r"""[.!?…]+(?=[\s"'”’)\]]|$)""", text))


def word_frequency(text, top_words=5):
    frequency = Counter(get_words(text))
    return {"all": dict(frequency), "top": dict(frequency.most_common(top_words))}


def calculate(text, top_words=5):
    words = calc_words(text)
    characters_wo = calc_character(text)
    characters = len(text)
    lines = calc_lines(text)
    sentences = calc_sentences(text)
    avg_word = avg_word_length(text)
    frequency = word_frequency(text, top_words)

    return {
        "text": text,
        "characters_without_space": characters_wo,
        "characters_with_space": characters,
        "lines": lines,
        "sentences": sentences,
        "avg_word_length": avg_word,
        "frequency": frequency["all"],
        "top_word_frequency": frequency["top"],
        "words": words,
    }


def handle_summary(text):
    lines = calc_lines(text)
    sentences = calc_sentences(text)
    avg_word = avg_word_length(text)
    return {"lines": lines, "sentences": sentences, "avg_word_length": avg_word}


def handle_punctuation(text):
    return re.sub(r"(\w['’.](?=\w))|[^\w\s]", lambda m: m.group(1) or "", text)


def handle_uppercase(text):
    return text.upper()


def handle_lowercase(text):
    return text.lower()


def handle_capitalize(text):
    return re.sub(r"\w+(?:['’]\w+)*", lambda m: m.group().capitalize(), text)


def text_transform(
    text, uppercase=False, lowercase=False, capitalize=False, clean_punctuation=False
):
    if uppercase:
        text = handle_uppercase(text)

    if lowercase:
        text = handle_lowercase(text)

    if capitalize:
        text = handle_capitalize(text)

    if clean_punctuation:
        text = handle_punctuation(text)
    return text
