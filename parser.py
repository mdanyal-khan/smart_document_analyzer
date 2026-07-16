"""
parser.py
---------
Output parsers used across the chains.

The quiz task needs *structured* JSON output rather than free text, so
this module defines a small `RunnableLambda`-compatible function that
safely parses the model's JSON string into a Python dict, tolerating
common LLM quirks (markdown code fences, stray whitespace) and never
raising an unhandled exception into the UI layer.
"""

from __future__ import annotations

import json
import re
from typing import Any, TypedDict


class QuizQuestion(TypedDict):
    question: str
    options: dict[str, str]
    correct_answer: str
    explanation: str


class QuizPayload(TypedDict):
    questions: list[QuizQuestion]


_FENCE_RE = re.compile(r"^```(?:json)?|```$", re.MULTILINE)
_TRAILING_COMMA_RE = re.compile(r",(\s*[}\]])")
_SMART_QUOTES = {"\u201c": '"', "\u201d": '"', "\u2018": "'", "\u2019": "'"}


def _strip_code_fences(text: str) -> str:
    """Remove ```json ... ``` fences that models sometimes wrap output in."""
    return _FENCE_RE.sub("", text).strip()


def _normalize_quotes(text: str) -> str:
    """Swap curly/smart quotes for straight ones (common Qwen quirk)."""
    for smart, straight in _SMART_QUOTES.items():
        text = text.replace(smart, straight)
    return text


def _drop_trailing_commas(text: str) -> str:
    """Remove trailing commas before `}` / `]`, which `json.loads` rejects
    but small instruct models frequently emit."""
    return _TRAILING_COMMA_RE.sub(r"\1", text)


def _extract_braced_block(text: str) -> str | None:
    """Find the first `{...}` block using brace-depth counting rather than
    a greedy regex, so trailing junk after a valid object doesn't break
    the match (a greedy `\\{.*\\}` grabs everything up to the *last* `}`
    in the whole string, which breaks the moment the model adds any
    trailing commentary)."""
    start = text.find("{")
    if start == -1:
        return None
    depth = 0
    for i, ch in enumerate(text[start:], start):
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[start : i + 1]
    return None


def _try_load(text: str) -> QuizPayload | None:
    try:
        payload = json.loads(text)
    except json.JSONDecodeError:
        return None
    if isinstance(payload, dict) and isinstance(payload.get("questions"), list):
        return payload  # type: ignore[return-value]
    return None


def parse_quiz_json(raw_text: str) -> QuizPayload:
    """Parse the raw LLM string output for the quiz task into a dict.

    This function is designed to be wrapped in a `RunnableLambda` inside
    chains.py. It never raises; on failure it returns a payload with an
    empty question list plus an "error" key the UI can check for.

    Small instruct models (like Qwen2.5-7B) reliably produce JSON-*shaped*
    text but not always strictly valid JSON, so this tries a series of
    increasingly forgiving repairs before giving up:
      1. plain `json.loads` on the fenced/whitespace-stripped text
      2. same, after normalizing smart quotes + trailing commas
      3. isolate the outermost `{...}` block (brace-depth aware, not a
         greedy regex) and retry both of the above on just that block
    """
    cleaned = _strip_code_fences(raw_text)

    for candidate in (cleaned, _drop_trailing_commas(_normalize_quotes(cleaned))):
        payload = _try_load(candidate)
        if payload is not None:
            return payload

    block = _extract_braced_block(cleaned)
    if block:
        for candidate in (block, _drop_trailing_commas(_normalize_quotes(block))):
            payload = _try_load(candidate)
            if payload is not None:
                return payload

    return {"questions": [], "error": "Could not parse quiz output as JSON."}  # type: ignore[typeddict-item]


def parse_keywords(raw_text: str) -> list[str]:
    """Turn a comma-separated keyword string into a clean list."""
    if not raw_text:
        return []
    return [kw.strip() for kw in raw_text.split(",") if kw.strip()]


def parse_sentiment(raw_text: str) -> dict[str, Any]:
    """Parse the structured 'Sentiment / Confidence / Explanation' block."""
    result = {"sentiment": "Unknown", "confidence": "Unknown", "explanation": raw_text.strip()}
    for line in raw_text.splitlines():
        if ":" not in line:
            continue
        key, _, value = line.partition(":")
        key = key.strip().lower()
        value = value.strip()
        if key == "sentiment":
            result["sentiment"] = value
        elif key == "confidence":
            result["confidence"] = value
        elif key == "explanation":
            result["explanation"] = value
    return result
