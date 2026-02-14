"""Word Count Validator - A class-based validator with configurable parameters.

Demonstrates:
- Class-based validator pattern with constructor arguments
- Using @register_validator decorator
- Returning PassResult and FailResult with fix_value
- Supporting the on_fail="fix" action with automatic truncation

Example:
    >>> from guardrails import Guard
    >>> from src.validators.word_count_validator import WordCountValidator
    >>> guard = Guard().use(WordCountValidator(min_words=10, max_words=100))
    >>> result = guard.validate("Hello world")
"""

from typing import Any, Dict, List, Optional

from guardrails.validator_base import (
    Validator,
    register_validator,
)
from guardrails.classes.validation.validation_result import (
    FailResult,
    PassResult,
    ValidationResult,
)


@register_validator(name="custom/word_count", data_type="string")
class WordCountValidator(Validator):
    """Validates that text output contains a word count within a specified range.

    This validator checks whether the LLM output has an acceptable number
    of words. It supports automatic fixing by truncating text that exceeds
    the maximum word count.

    Attributes:
        min_words: Minimum number of words required. Defaults to 1.
        max_words: Maximum number of words allowed. Defaults to 500.
    """

    def __init__(
        self,
        min_words: int = 1,
        max_words: int = 500,
        on_fail: Optional[str] = None,
        **kwargs,
    ):
        """Initialize the WordCountValidator.

        Args:
            min_words: Minimum number of words required.
            max_words: Maximum number of words allowed.
            on_fail: Action to take when validation fails.
                One of: "reask", "fix", "filter", "refrain", "noop", "exception".
            **kwargs: Additional keyword arguments passed to the base Validator.
        """
        super().__init__(on_fail=on_fail, min_words=min_words, max_words=max_words, **kwargs)
        self.min_words = min_words
        self.max_words = max_words

        if min_words < 0:
            raise ValueError("min_words must be non-negative")
        if max_words < min_words:
            raise ValueError("max_words must be >= min_words")

    def _validate(self, value: Any, metadata: Dict[str, Any]) -> ValidationResult:
        """Validate that the value has an acceptable word count.

        Args:
            value: The string value to validate.
            metadata: Runtime metadata from the Guard call.

        Returns:
            PassResult if word count is within range, FailResult otherwise.
        """
        if not isinstance(value, str):
            return FailResult(
                error_message=f"Expected string, got {type(value).__name__}",
            )

        word_count = len(value.split())

        if word_count < self.min_words:
            return FailResult(
                error_message=(
                    f"Text has {word_count} words, but minimum is {self.min_words}. "
                    f"Please expand the response to at least {self.min_words} words."
                ),
            )

        if word_count > self.max_words:
            # Provide a fix_value by truncating to max_words
            truncated = " ".join(value.split()[: self.max_words])
            return FailResult(
                error_message=(
                    f"Text has {word_count} words, but maximum is {self.max_words}. "
                    f"Please shorten the response to at most {self.max_words} words."
                ),
                fix_value=truncated,
            )

        return PassResult()
