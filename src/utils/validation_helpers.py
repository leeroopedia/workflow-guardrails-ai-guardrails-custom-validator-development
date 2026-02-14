"""Helper utilities for building custom validators.

Provides common text processing functions used across multiple
validator implementations.
"""

import re
from typing import List


def count_words(text: str) -> int:
    """Count the number of words in a text string.

    Args:
        text: The input text to count words in.

    Returns:
        The number of whitespace-separated words.
    """
    if not text or not text.strip():
        return 0
    return len(text.split())


def normalize_text(text: str) -> str:
    """Normalize text by lowercasing and collapsing whitespace.

    Args:
        text: The input text to normalize.

    Returns:
        Normalized text with lowercase characters and single spaces.
    """
    text = text.lower().strip()
    text = re.sub(r"\s+", " ", text)
    return text


def truncate_to_word_count(text: str, max_words: int) -> str:
    """Truncate text to a maximum number of words.

    Args:
        text: The input text to truncate.
        max_words: The maximum number of words to keep.

    Returns:
        The truncated text containing at most max_words words.
    """
    words = text.split()
    if len(words) <= max_words:
        return text
    return " ".join(words[:max_words])


def extract_sentences(text: str) -> List[str]:
    """Split text into sentences using simple heuristics.

    Args:
        text: The input text to split.

    Returns:
        A list of sentence strings.
    """
    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    return [s for s in sentences if s]
