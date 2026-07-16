"""
utils.py
--------
Small, dependency-free helper functions shared across the app.
Kept separate from chains.py so pure-Python utilities (no LangChain
imports) are easy to unit test in isolation.
"""

from __future__ import annotations

import math

from config import MAX_CHARACTERS_FOR_LLM, WORDS_PER_MINUTE


def truncate_for_llm(text: str, limit: int = MAX_CHARACTERS_FOR_LLM) -> str:
    """Truncate very long documents before sending them to the model.

    Inference APIs have finite context windows; silently truncating
    (with a clear marker) is friendlier than crashing on a 200-page PDF.
    """
    if len(text) <= limit:
        return text
    return text[:limit] + "\n\n[...document truncated for length...]"


def compute_word_count(text: str) -> int:
    """Return the number of whitespace-separated words in ``text``."""
    return len(text.split())


def compute_char_count(text: str) -> int:
    """Return the total character count of ``text``."""
    return len(text)


def compute_reading_time_minutes(word_count: int) -> int:
    """Estimate reading time in whole minutes, minimum of 1."""
    return max(1, math.ceil(word_count / WORDS_PER_MINUTE))


def format_stats(text: str) -> dict[str, int]:
    """Compute the trio of document statistics used by RunnableAssign."""
    word_count = compute_word_count(text)
    return {
        "word_count": word_count,
        "char_count": compute_char_count(text),
        "reading_time_minutes": compute_reading_time_minutes(word_count),
    }


def friendly_error_message(exc: Exception) -> str:
    """Map an exception to a short, user-facing message.

    Falls back to the exception's own message for known custom
    exception types (which are already written to be user-friendly),
    and to a generic message for anything unexpected.
    """
    known_message = str(exc)
    if known_message:
        return known_message
    return "Something went wrong while processing your request. Please try again."
