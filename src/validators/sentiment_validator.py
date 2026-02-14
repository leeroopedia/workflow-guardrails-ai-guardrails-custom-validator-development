"""Sentiment Validator - An ML-based validator demonstrating inference patterns.

Demonstrates:
- ML-based validation using an external model
- Local vs. remote inference via _inference_local / _inference_remote
- Initializing heavy resources (models) in __init__
- Using metadata for runtime configuration

Example:
    >>> from guardrails import Guard
    >>> from src.validators.sentiment_validator import SentimentValidator
    >>> guard = Guard().use(
    ...     SentimentValidator(
    ...         target_sentiment="positive",
    ...         threshold=0.7,
    ...     )
    ... )
    >>> result = guard.validate("I love this product!")
"""

import logging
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

logger = logging.getLogger(__name__)

# Simple keyword-based sentiment scoring used as a fallback
# when no ML model is available. Replace with a real model
# (e.g., HuggingFace transformers pipeline) in production.
POSITIVE_KEYWORDS = {
    "good", "great", "excellent", "amazing", "wonderful", "fantastic",
    "love", "happy", "pleased", "awesome", "best", "perfect", "glad",
    "brilliant", "outstanding", "superb", "enjoy", "delightful",
}

NEGATIVE_KEYWORDS = {
    "bad", "terrible", "horrible", "awful", "worst", "hate", "angry",
    "sad", "disappointed", "poor", "ugly", "disgusting", "annoying",
    "frustrating", "painful", "dreadful", "miserable", "useless",
}


def _keyword_sentiment_score(text: str) -> Dict[str, float]:
    """Compute a simple keyword-based sentiment score.

    This is a placeholder for demonstration purposes. In a production
    validator, replace this with a real ML model (e.g., a HuggingFace
    transformers sentiment analysis pipeline).

    Args:
        text: The text to score.

    Returns:
        A dict with "positive", "negative", and "neutral" scores.
    """
    words = set(text.lower().split())
    pos_count = len(words & POSITIVE_KEYWORDS)
    neg_count = len(words & NEGATIVE_KEYWORDS)
    total = pos_count + neg_count

    if total == 0:
        return {"positive": 0.33, "negative": 0.33, "neutral": 0.34}

    pos_score = pos_count / total
    neg_score = neg_count / total
    neutral_score = max(0.0, 1.0 - pos_score - neg_score)
    return {
        "positive": round(pos_score, 3),
        "negative": round(neg_score, 3),
        "neutral": round(neutral_score, 3),
    }


@register_validator(name="custom/sentiment", data_type="string")
class SentimentValidator(Validator):
    """Validates that text has the desired sentiment (positive, negative, or neutral).

    Uses a simple keyword-based scorer by default. For production use,
    replace _inference_local with a real ML model such as a HuggingFace
    transformers sentiment analysis pipeline.

    Attributes:
        target_sentiment: The desired sentiment ("positive", "negative", "neutral").
        threshold: Minimum confidence score to pass validation. Defaults to 0.5.
    """

    def __init__(
        self,
        target_sentiment: str = "positive",
        threshold: float = 0.5,
        on_fail: Optional[str] = None,
        **kwargs,
    ):
        """Initialize the SentimentValidator.

        Args:
            target_sentiment: The desired sentiment label.
            threshold: Minimum confidence for the target sentiment.
            on_fail: Action to take when validation fails.
            **kwargs: Additional keyword arguments for the base Validator.
        """
        super().__init__(
            on_fail=on_fail,
            target_sentiment=target_sentiment,
            threshold=threshold,
            **kwargs,
        )
        self.target_sentiment = target_sentiment.lower()
        self.threshold = threshold

        if self.target_sentiment not in ("positive", "negative", "neutral"):
            raise ValueError(
                f"target_sentiment must be 'positive', 'negative', or 'neutral', "
                f"got '{self.target_sentiment}'"
            )
        if not 0.0 <= self.threshold <= 1.0:
            raise ValueError("threshold must be between 0.0 and 1.0")

        logger.info(
            "SentimentValidator initialized: target=%s, threshold=%.2f",
            self.target_sentiment,
            self.threshold,
        )

    def _inference_local(self, model_input: Any) -> Dict[str, float]:
        """Run local sentiment inference.

        In production, replace this with a real ML pipeline, e.g.:
            from transformers import pipeline
            self.classifier = pipeline("sentiment-analysis")
            return self.classifier(model_input)

        Args:
            model_input: The text to analyze.

        Returns:
            A dict mapping sentiment labels to confidence scores.
        """
        return _keyword_sentiment_score(model_input)

    def _validate(self, value: Any, metadata: Dict[str, Any]) -> ValidationResult:
        """Validate that the text has the desired sentiment.

        Args:
            value: The string value to validate.
            metadata: Runtime metadata. Supports optional keys:
                - "sentiment_threshold": Override the default threshold.

        Returns:
            PassResult if sentiment matches, FailResult otherwise.
        """
        if not isinstance(value, str):
            return FailResult(
                error_message=f"Expected string, got {type(value).__name__}",
            )

        # Allow runtime threshold override via metadata
        threshold = metadata.get("sentiment_threshold", self.threshold)

        scores = self._inference_local(value)
        target_score = scores.get(self.target_sentiment, 0.0)

        if target_score >= threshold:
            return PassResult()

        # Find the dominant sentiment for the error message
        dominant = max(scores, key=scores.get)  # type: ignore[arg-type]

        return FailResult(
            error_message=(
                f"Text sentiment is '{dominant}' (score={scores[dominant]:.2f}), "
                f"but '{self.target_sentiment}' was required "
                f"(score={target_score:.2f}, threshold={threshold:.2f}). "
                f"Please rewrite with a more {self.target_sentiment} tone."
            ),
        )
