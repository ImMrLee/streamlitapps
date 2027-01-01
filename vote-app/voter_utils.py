"""Helpers for QQ-number voter credentials."""

from __future__ import annotations

import re

_QQ_PATTERN = re.compile(r"^[1-9][0-9]{4,10}$")


def normalize_qq(value: str) -> str:
    """Trim surrounding whitespace from a QQ number."""
    return value.strip()


def is_valid_qq(value: str) -> bool:
    """Return whether the value looks like a QQ number (5-11 digits, no leading zero)."""
    return bool(_QQ_PATTERN.fullmatch(normalize_qq(value)))
