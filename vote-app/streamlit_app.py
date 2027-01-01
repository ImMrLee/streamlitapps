"""Entry point for the Streamlit voting app."""

import logging

import streamlit as st

from db import init_db
from poll_config import sync_poll

logger = logging.getLogger(__name__)

st.set_page_config(page_icon="🗳️")

try:
    init_db()
    st.session_state["poll_warnings"] = sync_poll()
except Exception:
    logger.exception("Failed to initialize the database")
    st.error(
        "无法连接数据库。请检查 Secrets 中的 [database] url 配置是否正确，然后刷新页面。",
        icon=":material/database:",
    )
    st.stop()

pages = [
    st.Page("app_pages/vote.py", title="投票", icon=":material/how_to_vote:", default=True),
    st.Page("app_pages/admin.py", title="管理", icon=":material/settings:"),
]
nav = st.navigation(pages)
nav.run()
