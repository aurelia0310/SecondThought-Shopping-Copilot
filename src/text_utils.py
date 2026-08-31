"""
Small text-processing helpers shared across the agent.
"""

import re

from .config import STOPWORDS


TOKEN_RE = re.compile(r"[a-z0-9]+", re.IGNORECASE)


def flatten_text(value: object) -> str:
    """
    Convert catalog fields into searchable plain text.

    Amazon metadata can contain strings, lists or dictionaries, so this
    function normalises them into one consistent string representation.
    """
    if value is None:
        return ""

    if isinstance(value, dict):
        return " ".join(f"{key} {item}" for key, item in value.items())

    if isinstance(value, list):
        return " ".join(str(item) for item in value)

    return str(value)


def extract_terms(value: str) -> list[str]:
    """
    Convert text into lowercase search terms while removing common words.
    """
    return [
        token.lower()
        for token in TOKEN_RE.findall(value)
        if len(token) > 1 and token.lower() not in STOPWORDS
    ]