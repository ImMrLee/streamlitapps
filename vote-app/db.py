"""Database schema and data access for the voting app.

Works with any SQLAlchemy-supported database. By default the app uses a local
SQLite file inside the app container (temporary storage for one-day votes).
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Literal

import sqlalchemy as sa
import streamlit as st
from sqlalchemy.exc import IntegrityError
from streamlit.connections import SQLConnection

from settings import database_url
from voter_utils import is_valid_qq, normalize_qq

VoteResult = Literal["ok", "already", "closed", "invalid"]
MAIN_POLL_ID = "main-poll"

metadata = sa.MetaData()

polls = sa.Table(
    "polls",
    metadata,
    sa.Column("id", sa.String(32), primary_key=True),
    sa.Column("question", sa.Text, nullable=False),
    sa.Column("is_closed", sa.Boolean, nullable=False, default=False),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
)

options = sa.Table(
    "options",
    metadata,
    sa.Column("id", sa.String(32), primary_key=True),
    sa.Column("poll_id", sa.String(32), sa.ForeignKey("polls.id"), nullable=False, index=True),
    sa.Column("label", sa.Text, nullable=False),
    sa.Column("description", sa.Text, nullable=False, default=""),
    sa.Column("position", sa.Integer, nullable=False),
)

votes = sa.Table(
    "votes",
    metadata,
    sa.Column("id", sa.String(32), primary_key=True),
    sa.Column("poll_id", sa.String(32), sa.ForeignKey("polls.id"), nullable=False, index=True),
    sa.Column("option_id", sa.String(32), sa.ForeignKey("options.id"), nullable=False, index=True),
    sa.Column("voter_id", sa.String(64), nullable=False),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    sa.UniqueConstraint("poll_id", "voter_id", name="uq_votes_poll_voter"),
)


def get_connection() -> SQLConnection:
    """Return the cached SQL connection for the configured database."""
    url = database_url()
    kwargs: dict[str, Any] = {}
    if url.startswith("sqlite"):
        # Temporary local database: allow cross-thread use and wait on locks.
        kwargs["connect_args"] = {"check_same_thread": False, "timeout": 30}
    else:
        kwargs["pool_pre_ping"] = True
        kwargs["pool_recycle"] = 1800
    return st.connection("vote_db", type="sql", url=url, **kwargs)


@st.cache_resource
def _init_schema(url: str) -> None:
    connection = get_connection()
    metadata.create_all(connection.engine)
    # Existing local/temporary databases from before option descriptions existed.
    inspector = sa.inspect(connection.engine)
    if "options" in inspector.get_table_names():
        columns = {str(column["name"]) for column in inspector.get_columns("options")}
        if "description" not in columns:
            with connection.engine.begin() as conn:
                conn.execute(
                    sa.text(
                        "ALTER TABLE options ADD COLUMN description TEXT NOT NULL DEFAULT ''"
                    )
                )


def init_db() -> None:
    """Create tables if they do not exist yet (once per database URL)."""
    _init_schema(database_url())


def list_polls() -> list[dict[str, Any]]:
    """Return all polls, newest first, with vote and option counts."""
    vote_count = sa.func.count(votes.c.id).label("vote_count")
    option_count = (
        sa.select(sa.func.count(options.c.id))
        .where(options.c.poll_id == polls.c.id)
        .scalar_subquery()
        .label("option_count")
    )
    stmt = (
        sa.select(
            polls.c.id,
            polls.c.question,
            polls.c.is_closed,
            polls.c.created_at,
            vote_count,
            option_count,
        )
        .select_from(polls.outerjoin(votes, votes.c.poll_id == polls.c.id))
        .group_by(polls.c.id, polls.c.question, polls.c.is_closed, polls.c.created_at)
        .order_by(polls.c.created_at.desc(), polls.c.id.desc())
    )
    with get_connection().session as session:
        rows = session.execute(stmt).all()
    return [dict(row._mapping) for row in rows]


def get_options(poll_id: str) -> list[dict[str, Any]]:
    """Return a poll's options (with descriptions) in display order."""
    stmt = (
        sa.select(options.c.id, options.c.label, options.c.description)
        .where(options.c.poll_id == poll_id)
        .order_by(options.c.position)
    )
    with get_connection().session as session:
        rows = session.execute(stmt).all()
    return [dict(row._mapping) for row in rows]


def get_results(poll_id: str) -> list[dict[str, Any]]:
    """Return each option of a poll with its current vote count."""
    vote_count = sa.func.count(votes.c.id).label("votes")
    stmt = (
        sa.select(options.c.id, options.c.label, vote_count)
        .select_from(options.outerjoin(votes, votes.c.option_id == options.c.id))
        .where(options.c.poll_id == poll_id)
        .group_by(options.c.id, options.c.label, options.c.position)
        .order_by(options.c.position)
    )
    with get_connection().session as session:
        rows = session.execute(stmt).all()
    return [dict(row._mapping) for row in rows]


def get_user_vote(poll_id: str, voter_qq: str) -> str | None:
    """Return the option a QQ number chose for a poll, if any."""
    qq = normalize_qq(voter_qq)
    stmt = sa.select(votes.c.option_id).where(
        votes.c.poll_id == poll_id,
        votes.c.voter_id == qq,
    )
    with get_connection().session as session:
        return session.execute(stmt).scalar_one_or_none()


def cast_vote(poll_id: str, option_id: str, voter_qq: str) -> VoteResult:
    """Record a vote, enforcing one vote per QQ number and poll at the database level."""
    qq = normalize_qq(voter_qq)
    if not is_valid_qq(qq):
        return "invalid"
    now = datetime.now(timezone.utc)
    with get_connection().session as session:
        poll = session.execute(
            sa.select(polls.c.is_closed).where(polls.c.id == poll_id)
        ).one_or_none()
        if poll is None:
            return "invalid"
        if poll.is_closed:
            return "closed"

        option_exists = session.execute(
            sa.select(options.c.id).where(
                options.c.id == option_id,
                options.c.poll_id == poll_id,
            )
        ).scalar_one_or_none()
        if option_exists is None:
            return "invalid"

        existing = session.execute(
            sa.select(votes.c.id).where(
                votes.c.poll_id == poll_id,
                votes.c.voter_id == qq,
            )
        ).scalar_one_or_none()
        if existing is not None:
            return "already"

        try:
            session.execute(
                sa.insert(votes).values(
                    id=uuid.uuid4().hex,
                    poll_id=poll_id,
                    option_id=option_id,
                    voter_id=qq,
                    created_at=now,
                )
            )
            session.commit()
        except IntegrityError:
            # Another request with the same QQ number won the race.
            session.rollback()
            return "already"
    return "ok"


def set_poll_closed(poll_id: str, closed: bool) -> None:
    """Open or close a poll."""
    with get_connection().session as session:
        session.execute(
            sa.update(polls).where(polls.c.id == poll_id).values(is_closed=closed)
        )
        session.commit()


def reset_poll_votes(poll_id: str) -> None:
    """Delete all votes of a poll while keeping the poll and its options."""
    with get_connection().session as session:
        session.execute(sa.delete(votes).where(votes.c.poll_id == poll_id))
        session.commit()


def list_vote_records(poll_id: str) -> list[dict[str, Any]]:
    """Return each vote of a poll with its QQ number, option label, and time."""
    stmt = (
        sa.select(
            votes.c.voter_id.label("qq"),
            options.c.label.label("option"),
            votes.c.created_at,
        )
        .select_from(votes.join(options, votes.c.option_id == options.c.id))
        .where(votes.c.poll_id == poll_id)
        .order_by(votes.c.created_at, votes.c.voter_id)
    )
    with get_connection().session as session:
        rows = session.execute(stmt).all()
    return [dict(row._mapping) for row in rows]
