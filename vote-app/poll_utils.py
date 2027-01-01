"""Validation helpers for poll content."""

from __future__ import annotations

OPTION_COUNT = 8
MAX_OPTION_LENGTH = 100
MAX_QUESTION_LENGTH = 200
MAX_DESCRIPTION_LENGTH = 200


def validate_poll_content(question: str, labels: list[str]) -> str | None:
    """Return an error message when the poll content is invalid, else ``None``."""
    if not question:
        return "投票问题不能为空。"
    if len(question) > MAX_QUESTION_LENGTH:
        return f"投票问题最多 {MAX_QUESTION_LENGTH} 个字符。"
    if len(labels) != OPTION_COUNT:
        return f"需要正好 {OPTION_COUNT} 个非空选项（当前 {len(labels)} 个）。"
    if any(len(label) > MAX_OPTION_LENGTH for label in labels):
        return f"每个选项最多 {MAX_OPTION_LENGTH} 个字符。"
    if len(set(labels)) != len(labels):
        return "选项不能重复。"
    return None
