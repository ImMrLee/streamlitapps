"""Runtime settings read from environment variables or Streamlit secrets."""

from __future__ import annotations

import os

import streamlit as st

LOCAL_SQLITE_URL = "sqlite:///votes.db"


def database_url() -> str:
    """Return the SQLAlchemy URL for the shared database."""
    env_url = os.environ.get("VOTE_DB_URL", "").strip()
    if env_url:
        return env_url
    try:
        secret_url = str(st.secrets["database"]["url"]).strip()
    except (KeyError, FileNotFoundError, TypeError):
        secret_url = ""
    return secret_url or LOCAL_SQLITE_URL


def using_local_sqlite() -> bool:
    """Whether the app falls back to the local, non-persistent SQLite file."""
    return database_url().startswith("sqlite")


def admin_password() -> str:
    """Return the configured admin password, or an empty string if not set."""
    env_password = os.environ.get("VOTE_ADMIN_PASSWORD", "")
    if env_password:
        return env_password
    try:
        return str(st.secrets["admin"]["password"])
    except (KeyError, FileNotFoundError, TypeError):
        return ""
