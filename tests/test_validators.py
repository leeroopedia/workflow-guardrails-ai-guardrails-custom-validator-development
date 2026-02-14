"""Tests for all custom validators.

Run with:
    pytest tests/test_validators.py -v
"""

import pytest

from src.validators.word_count_validator import WordCountValidator
from src.validators.sentiment_validator import SentimentValidator
from src.validators.regex_pattern_validator import RegexPatternValidator
from src.validators.profanity_free_validator import ProfanityFreeValidator
from guardrails.classes.validation.validation_result import (
    FailResult,
    PassResult,
)


# --- WordCountValidator Tests ---


class TestWordCountValidator:
    """Tests for the WordCountValidator."""

    def test_pass_within_range(self):
        v = WordCountValidator(min_words=3, max_words=10)
        result = v.validate("This is a test sentence.", {})
        assert isinstance(result, PassResult)

    def test_fail_too_short(self):
        v = WordCountValidator(min_words=5, max_words=100)
        result = v.validate("Too short.", {})
        assert isinstance(result, FailResult)
        assert "2 words" in result.error_message
        assert "minimum is 5" in result.error_message

    def test_fail_too_long_with_fix(self):
        v = WordCountValidator(min_words=1, max_words=3)
        result = v.validate("one two three four five", {})
        assert isinstance(result, FailResult)
        assert result.fix_value == "one two three"

    def test_exact_min_boundary(self):
        v = WordCountValidator(min_words=3, max_words=10)
        result = v.validate("one two three", {})
        assert isinstance(result, PassResult)

    def test_exact_max_boundary(self):
        v = WordCountValidator(min_words=1, max_words=3)
        result = v.validate("one two three", {})
        assert isinstance(result, PassResult)

    def test_non_string_input(self):
        v = WordCountValidator(min_words=1, max_words=10)
        result = v.validate(123, {})
        assert isinstance(result, FailResult)

    def test_invalid_params(self):
        with pytest.raises(ValueError, match="min_words must be non-negative"):
            WordCountValidator(min_words=-1, max_words=10)

        with pytest.raises(ValueError, match="max_words must be >= min_words"):
            WordCountValidator(min_words=10, max_words=5)


# --- SentimentValidator Tests ---


class TestSentimentValidator:
    """Tests for the SentimentValidator."""

    def test_pass_positive(self):
        v = SentimentValidator(target_sentiment="positive", threshold=0.3)
        result = v.validate("This is great and amazing!", {})
        assert isinstance(result, PassResult)

    def test_fail_negative_when_positive_required(self):
        v = SentimentValidator(target_sentiment="positive", threshold=0.5)
        result = v.validate("This is terrible and awful.", {})
        assert isinstance(result, FailResult)

    def test_pass_negative_target(self):
        v = SentimentValidator(target_sentiment="negative", threshold=0.3)
        result = v.validate("This is terrible and awful.", {})
        assert isinstance(result, PassResult)

    def test_neutral_text(self):
        v = SentimentValidator(target_sentiment="positive", threshold=0.5)
        result = v.validate("The table is made of wood.", {})
        assert isinstance(result, FailResult)

    def test_metadata_threshold_override(self):
        v = SentimentValidator(target_sentiment="positive", threshold=0.9)
        # With default threshold 0.9, this would fail
        # But metadata overrides to 0.1, so it should pass
        result = v.validate(
            "This is good.", {"sentiment_threshold": 0.1}
        )
        assert isinstance(result, PassResult)

    def test_invalid_target_sentiment(self):
        with pytest.raises(ValueError, match="target_sentiment must be"):
            SentimentValidator(target_sentiment="angry")

    def test_invalid_threshold(self):
        with pytest.raises(ValueError, match="threshold must be"):
            SentimentValidator(threshold=1.5)


# --- RegexPatternValidator Tests ---


class TestRegexPatternValidator:
    """Tests for the RegexPatternValidator."""

    def test_pass_matching(self):
        v = RegexPatternValidator(pattern=r"^[A-Z].*\.$", match=True)
        result = v.validate("Hello world.", {})
        assert isinstance(result, PassResult)

    def test_fail_not_matching(self):
        v = RegexPatternValidator(pattern=r"^[A-Z].*\.$", match=True)
        result = v.validate("hello world", {})
        assert isinstance(result, FailResult)

    def test_fix_capitalization_and_period(self):
        v = RegexPatternValidator(pattern=r"^[A-Z].*\.$", match=True)
        result = v.validate("hello world", {})
        assert isinstance(result, FailResult)
        assert result.fix_value == "Hello world."

    def test_pass_not_matching_when_match_false(self):
        v = RegexPatternValidator(pattern=r"\d+", match=False)
        result = v.validate("no numbers here", {})
        assert isinstance(result, PassResult)

    def test_fail_matching_when_match_false(self):
        v = RegexPatternValidator(pattern=r"\d+", match=False)
        result = v.validate("contains 123 numbers", {})
        assert isinstance(result, FailResult)

    def test_error_spans(self):
        v = RegexPatternValidator(pattern=r"^[A-Z].*\.$", match=True)
        result = v.validate("hello world", {})
        assert isinstance(result, FailResult)
        assert result.error_spans is not None
        assert len(result.error_spans) >= 1

    def test_invalid_regex(self):
        with pytest.raises(ValueError, match="Invalid regex"):
            RegexPatternValidator(pattern=r"[invalid")

    def test_non_string_input(self):
        v = RegexPatternValidator(pattern=r".*")
        result = v.validate(42, {})
        assert isinstance(result, FailResult)


# --- ProfanityFreeValidator Tests ---


class TestProfanityFreeValidator:
    """Tests for the ProfanityFreeValidator."""

    def test_pass_clean_text(self):
        v = ProfanityFreeValidator(blocklist=["spam", "scam"])
        result = v.validate("This is clean text.", {})
        assert isinstance(result, PassResult)

    def test_fail_blocked_word(self):
        v = ProfanityFreeValidator(blocklist=["spam", "scam"])
        result = v.validate("This is spam content.", {})
        assert isinstance(result, FailResult)
        assert "spam" in result.error_message

    def test_fix_censors_word(self):
        v = ProfanityFreeValidator(blocklist=["spam"])
        result = v.validate("This is spam content.", {})
        assert isinstance(result, FailResult)
        assert result.fix_value is not None
        assert "s***" in result.fix_value

    def test_case_insensitive_by_default(self):
        v = ProfanityFreeValidator(blocklist=["spam"])
        result = v.validate("This is SPAM content.", {})
        assert isinstance(result, FailResult)

    def test_case_sensitive(self):
        v = ProfanityFreeValidator(blocklist=["spam"], case_sensitive=True)
        result = v.validate("This is SPAM content.", {})
        assert isinstance(result, PassResult)

    def test_extra_blocklist_from_metadata(self):
        v = ProfanityFreeValidator(blocklist=["spam"])
        result = v.validate(
            "This is gambling content.",
            {"extra_blocklist": ["gambling"]},
        )
        assert isinstance(result, FailResult)
        assert "gambling" in result.error_message

    def test_error_spans_mark_locations(self):
        v = ProfanityFreeValidator(blocklist=["spam"])
        text = "This is spam content."
        result = v.validate(text, {})
        assert isinstance(result, FailResult)
        assert result.error_spans is not None
        span = result.error_spans[0]
        assert text[span.start : span.end].lower() == "spam"

    def test_chunking_function_paragraph_split(self):
        v = ProfanityFreeValidator()
        # No paragraph break yet
        result = v._chunking_function("Hello world. This is text.")
        assert result == []

        # With paragraph break
        result = v._chunking_function("First paragraph.\n\nSecond paragraph.")
        assert len(result) == 2
        assert result[0] == "First paragraph."
        assert result[1] == "Second paragraph."

    def test_non_string_input(self):
        v = ProfanityFreeValidator()
        result = v.validate(["not", "a", "string"], {})
        assert isinstance(result, FailResult)
