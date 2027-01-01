"""Admin page: sign in, manage the single poll, view results and QQ vote records."""

from __future__ import annotations

import hmac
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

from db import (
    get_results,
    list_polls,
    list_vote_records,
    reset_poll_votes,
    set_poll_closed,
)
from poll_utils import OPTION_COUNT
from settings import admin_password, using_local_sqlite


def _logout() -> None:
    st.session_state["admin_ok"] = False
    st.session_state.pop("reset_target", None)


def _set_closed(poll_id: str, closed: bool) -> None:
    set_poll_closed(poll_id, closed)


def _ask_reset(poll_id: str, question: str) -> None:
    st.session_state["reset_target"] = {"id": poll_id, "question": question}


def _clear_reset_target() -> None:
    st.session_state.pop("reset_target", None)


@st.dialog("清空票数", icon=":material/restart_alt:", on_dismiss=_clear_reset_target)
def confirm_reset(poll_id: str, question: str) -> None:
    st.write(
        f"确定清空投票「{question}」的全部票数吗？投票本身和选项会保留，但已有票数无法恢复。"
    )
    with st.container(horizontal=True):
        if st.button("取消", key="cancel_reset"):
            _clear_reset_target()
            st.rerun()
        if st.button(
            "确认清空",
            type="primary",
            icon=":material/restart_alt:",
            key="confirm_reset",
        ):
            reset_poll_votes(poll_id)
            _clear_reset_target()
            st.rerun()


def _format_time(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    timezone_name = st.context.timezone
    try:
        tz = ZoneInfo(timezone_name) if timezone_name else timezone.utc
    except Exception:
        tz = timezone.utc
    return value.astimezone(tz).strftime("%Y-%m-%d %H:%M:%S")


st.title("管理投票")

password = admin_password()
if not password:
    st.error(
        "尚未配置管理员密码，管理功能已停用。请在 Secrets 中设置 [admin] password，然后刷新页面。",
        icon=":material/key:",
    )
    st.code(
        '[admin]\npassword = "换成你自己的强密码"',
        language="toml",
    )
    st.stop()

st.session_state.setdefault("admin_ok", False)

if not st.session_state.admin_ok:
    with st.form("admin_login"):
        entered = st.text_input("管理员密码", type="password", key="admin_password")
        login_clicked = st.form_submit_button(
            "登录",
            type="primary",
            icon=":material/login:",
            key="admin_login_submit",
        )
    if login_clicked:
        if hmac.compare_digest(entered, password):
            st.session_state["admin_ok"] = True
            st.rerun()
        else:
            st.error("密码不正确，请重试。", icon=":material/lock:")
    st.stop()

with st.container(horizontal=True, vertical_alignment="center"):
    st.caption(
        "数据存储：临时数据库（应用休眠唤醒、重启或重新部署后会清空）"
        if using_local_sqlite()
        else "数据存储：云端数据库"
    )
    st.button("退出管理", icon=":material/logout:", on_click=_logout, key="admin_logout")

if using_local_sqlite():
    st.caption(
        "提示：活动结束后请先在下方投票卡片点击「下载结果 CSV」留档；"
        "投票当天不要修改 Secrets 或推送代码，否则应用会重启并清空票数。"
    )

st.subheader("投票内容")
st.caption(
    "在项目根目录的 `poll.toml` 中修改：`question` 是投票问题，"
    f"`options` 是 {OPTION_COUNT} 个大选项（需要正好 {OPTION_COUNT} 个非空字符串）；"
    f"可选的 `descriptions` 是每个选项下面各自的说明（正好 {OPTION_COUNT} 项，可留空）。"
    "保存后刷新页面（部署在云上时提交到 GitHub 后会自动重新部署）自动同步；"
    "已有票数后修改不会覆盖，需要先点「清空票数」。"
)

warnings = st.session_state.get("poll_warnings", [])
if warnings:
    st.warning(
        "\n".join(f"- {item}" for item in warnings),
        title="poll.toml 配置提示",
        icon=":material/warning:",
    )

polls = list_polls()
configured_poll_id: str | None = None
if not polls:
    st.caption("还没有投票，请检查项目根目录的 poll.toml 是否存在且格式正确。")
else:
    for poll in polls:
        poll_id = str(poll["id"])
        question = str(poll["question"]).strip()
        option_count = int(poll["option_count"])
        is_closed = bool(poll["is_closed"])
        configured = bool(question) and option_count == OPTION_COUNT
        title = question if question else "投票（待填写）"

        with st.container(border=True):
            with st.container(horizontal=True, vertical_alignment="center"):
                st.markdown(f"**{title}**")
                if not configured:
                    st.badge("待填写", color="blue", icon=":material/edit_note:")
                elif is_closed:
                    st.badge("已结束", color="gray", icon=":material/lock:")
                else:
                    st.badge("进行中", color="green", icon=":material/how_to_vote:")

            if not configured:
                st.caption(
                    f"请在项目根目录 poll.toml 中填写 question 和 {OPTION_COUNT} 个 options"
                    "（每个选项都不能为空），保存后刷新页面。"
                )
                continue

            configured_poll_id = poll_id
            st.caption(
                f"{int(poll['vote_count'])} 票 · {option_count} 个选项 · "
                f"创建于 {_format_time(poll['created_at'])}"
            )
            result_rows = get_results(poll_id)
            total_votes = sum(int(row["votes"]) for row in result_rows)
            results_df = pd.DataFrame(
                [
                    {
                        "选项": str(row["label"]),
                        "票数": int(row["votes"]),
                        "占比": (
                            f"{int(row['votes']) / total_votes:.1%}"
                            if total_votes
                            else "0.0%"
                        ),
                    }
                    for row in result_rows
                ]
            )
            with st.container(horizontal=True):
                if is_closed:
                    st.button(
                        "重新开放",
                        key=f"open_{poll_id}",
                        icon=":material/play_arrow:",
                        on_click=_set_closed,
                        args=(poll_id, False),
                    )
                else:
                    st.button(
                        "结束投票",
                        key=f"close_{poll_id}",
                        icon=":material/stop_circle:",
                        on_click=_set_closed,
                        args=(poll_id, True),
                    )
                st.button(
                    "清空票数",
                    key=f"reset_{poll_id}",
                    icon=":material/restart_alt:",
                    on_click=_ask_reset,
                    args=(poll_id, question),
                )
                st.download_button(
                    "下载结果 CSV",
                    data=results_df.to_csv(index=False).encode("utf-8-sig"),
                    file_name="poll_results.csv",
                    mime="text/csv",
                    icon=":material/download:",
                    key=f"download_results_{poll_id}",
                )

st.subheader("投票记录（QQ 号）")
st.caption(
    "这里显示已投票的 QQ 号和所选选项；每个 QQ 号只能投一票。"
    "活动结束后可下载 CSV 留档。"
)
if configured_poll_id is None:
    st.caption("填写好投票内容并有人投票后，这里会显示记录。")
else:
    records = list_vote_records(configured_poll_id)
    if records:
        records_df = pd.DataFrame(
            [
                {
                    "QQ号": str(row["qq"]),
                    "所选选项": str(row["option"]),
                    "投票时间": _format_time(row["created_at"]),
                }
                for row in records
            ]
        )
        st.caption(f"共 {len(records_df)} 条投票记录")
        st.dataframe(
            records_df,
            hide_index=True,
            height=min(420, 40 + 35 * len(records_df)),
            alt="投票记录列表，每行包含 QQ 号、所选选项和投票时间",
        )
        st.download_button(
            "下载投票记录 CSV",
            data=records_df.to_csv(index=False).encode("utf-8-sig"),
            file_name="vote_records.csv",
            mime="text/csv",
            icon=":material/download:",
            key="download_records",
        )
    else:
        st.caption("还没有人投票。")

target = st.session_state.get("reset_target")
if target:
    confirm_reset(str(target["id"]), str(target["question"]))
