"""Tests for utility functions.

Run with:
    pytest tests/test_utils.py -v
"""

from src.utils.validation_helpers import (
    count_words,
    normalize_text,
    truncate_to_word_count,
    extract_sentences,
)


class TestCountWords:
    def test_normal_text(self):
        assert count_words("hello world") == 2

    def test_empty_string(self):
        assert count_words("") == 0

    def test_whitespace_only(self):
        assert count_words("   ") == 0

    def test_single_word(self):
        assert count_words("hello") == 1

    def test_extra_whitespace(self):
        assert count_words("  hello   world  ") == 2


class TestNormalizeText:
    def test_lowercase(self):
        assert normalize_text("Hello WORLD") == "hello world"

    def test_collapse_whitespace(self):
        assert normalize_text("hello   world") == "hello world"

    def test_strip(self):
        assert normalize_text("  hello  ") == "hello"


class TestTruncateToWordCount:
    def test_under_limit(self):
        assert truncate_to_word_count("one two three", 5) == "one two three"

    def test_at_limit(self):
        assert truncate_to_word_count("one two three", 3) == "one two three"

    def test_over_limit(self):
        assert truncate_to_word_count("one two three four five", 3) == "one two three"


class TestExtractSentences:
    def test_single_sentence(self):
        assert extract_sentences("Hello world.") == ["Hello world."]

    def test_multiple_sentences(self):
        result = extract_sentences("First. Second! Third?")
        assert len(result) == 3

    def test_empty_string(self):
        assert extract_sentences("") == []
