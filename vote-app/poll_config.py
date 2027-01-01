"""Load the single poll (one question + 8 options + optional descriptions) from poll.toml."""

from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

import sqlalchemy as sa

from db import MAIN_POLL_ID, get_connection, options, polls, votes
from poll_utils import MAX_DESCRIPTION_LENGTH, OPTION_COUNT, validate_poll_content

DEFAULT_CONFIG_PATH = Path(__file__).resolve().parent / "poll.toml"


def poll_config_path() -> Path:
    """Path of poll.toml (overridable with VOTE_POLL_CONFIG for tests)."""
    override = os.environ.get("VOTE_POLL_CONFIG", "").strip()
    return Path(override) if override else DEFAULT_CONFIG_PATH


@dataclass
class PollConfig:
    question: str = ""
    options: list[str] = field(default_factory=list)
    descriptions: list[str] = field(default_factory=list)
    error: str | None = None


def load_poll_config(path: Path | None = None) -> tuple[PollConfig, list[str], bool]:
    """Return ``(config, warnings, ok)``.

    ``ok`` is ``False`` when the file is missing or cannot be parsed; callers
    should then leave the database untouched.
    """
    path = path or poll_config_path()
    if not path.exists():
        return PollConfig(), [f"未找到配置文件 {path.name}。"], False
    try:
        with path.open("rb") as file:
            data = tomllib.load(file)
    except tomllib.TOMLDecodeError as exc:
        return PollConfig(), [f"{path.name} 解析失败：{exc}"], False

    raw_question = data.get("question", "")
    raw_options = data.get("options", [])
    raw_descriptions = data.get("descriptions", None)
    if not isinstance(raw_question, str):
        return PollConfig(error="question 必须是字符串。"), [], True
    question = raw_question.strip()
    if not isinstance(raw_options, list):
        return (
            PollConfig(
                error=f'options 必须是包含 {OPTION_COUNT} 个字符串的数组，例如 ["选项1", ...]。'
            ),
            [],
            True,
        )
    if len(raw_options) != OPTION_COUNT:
        return (
            PollConfig(
                error=(
                    f"options 必须正好有 {OPTION_COUNT} 项"
                    f"（当前 {len(raw_options)} 项）。"
                )
            ),
            [],
            True,
        )
    if not all(isinstance(item, str) for item in raw_options):
        return PollConfig(error="options 里的每一项都必须是字符串。"), [], True

    labels = [item.strip() for item in raw_options]
    if not question and not any(labels):
        return PollConfig(), [], True

    if raw_descriptions is None:
        descriptions = [""] * OPTION_COUNT
    else:
        if not isinstance(raw_descriptions, list):
            return (
                PollConfig(
                    error=f"descriptions 必须是包含 {OPTION_COUNT} 个字符串的数组。"
                ),
                [],
                True,
            )
        if len(raw_descriptions) != OPTION_COUNT:
            return (
                PollConfig(
                    error=(
                        f"descriptions 必须正好有 {OPTION_COUNT} 项"
                        f"（当前 {len(raw_descriptions)} 项）。"
                    )
                ),
                [],
                True,
            )
        if not all(isinstance(item, str) for item in raw_descriptions):
            return (
                PollConfig(error="descriptions 里的每一项都必须是字符串。"),
                [],
                True,
            )
        descriptions = [item.strip() for item in raw_descriptions]
        if any(len(item) > MAX_DESCRIPTION_LENGTH for item in descriptions):
            return (
                PollConfig(
                    error=f"每个选项说明最多 {MAX_DESCRIPTION_LENGTH} 个字符。"
                ),
                [],
                True,
            )

    error = validate_poll_content(question, [label for label in labels if label])
    if error:
        return PollConfig(error=error), [], True
    return (
        PollConfig(question=question, options=labels, descriptions=descriptions),
        [],
        True,
    )


def _desired_options(
    labels: list[str], descriptions: list[str]
) -> list[dict[str, object]]:
    return [
        {
            "id": f"{MAIN_POLL_ID}-opt-{position}",
            "poll_id": MAIN_POLL_ID,
            "label": label,
            "description": descriptions[position] if position < len(descriptions) else "",
            "position": position,
        }
        for position, label in enumerate(labels)
    ]


def sync_poll() -> list[str]:
    """Create or update the poll to match poll.toml."""
    config, warnings, ok = load_poll_config()
    if not ok:
        return warnings

    now = datetime.now(timezone.utc)
    if config.error:
        warnings.append(f"投票内容未同步：{config.error}")
        with get_connection().session as session:
            exists = session.execute(
                sa.select(polls.c.id).where(polls.c.id == MAIN_POLL_ID)
            ).scalar_one_or_none()
            if exists is None:
                session.execute(
                    sa.insert(polls).values(
                        id=MAIN_POLL_ID,
                        question="",
                        is_closed=False,
                        created_at=now,
                    )
                )
                session.commit()
        return warnings

    with get_connection().session as session:
        existing = session.execute(
            sa.select(polls.c.question).where(polls.c.id == MAIN_POLL_ID)
        ).one_or_none()
        current_rows = session.execute(
            sa.select(options.c.label, options.c.description)
            .where(options.c.poll_id == MAIN_POLL_ID)
            .order_by(options.c.position)
        ).all()
        current_labels = [str(row.label) for row in current_rows]
        current_descriptions = [str(row.description) for row in current_rows]

        if existing is None:
            session.execute(
                sa.insert(polls).values(
                    id=MAIN_POLL_ID,
                    question=config.question,
                    is_closed=False,
                    created_at=now,
                )
            )
            if config.options:
                session.execute(
                    sa.insert(options),
                    _desired_options(config.options, config.descriptions),
                )
            session.commit()
            return warnings

        current_question = str(existing.question)
        desired_descriptions = config.descriptions or [""] * len(config.options)
        if (
            current_question == config.question
            and current_labels == config.options
            and current_descriptions == desired_descriptions
        ):
            return warnings

        vote_count = session.execute(
            sa.select(sa.func.count(votes.c.id)).where(
                votes.c.poll_id == MAIN_POLL_ID
            )
        ).scalar_one()
        if int(vote_count) > 0:
            warnings.append(
                "这个投票已有票数，poll.toml 中的修改未生效；"
                "如需修改内容或选项说明，请先在「管理」页清空票数。"
            )
            return warnings

        session.execute(
            sa.update(polls)
            .where(polls.c.id == MAIN_POLL_ID)
            .values(question=config.question)
        )
        if current_labels != config.options or current_descriptions != desired_descriptions:
            session.execute(
                sa.delete(options).where(options.c.poll_id == MAIN_POLL_ID)
            )
            if config.options:
                session.execute(
                    sa.insert(options),
                    _desired_options(config.options, config.descriptions),
                )
        session.commit()
    return warnings
