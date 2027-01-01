"""Voting page: enter a QQ number, pick one of 8 big options, watch live results."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from db import (
    cast_vote,
    get_options,
    get_results,
    get_user_vote,
    list_polls,
)
from poll_utils import OPTION_COUNT
from voter_utils import is_valid_qq, normalize_qq


def _render_results(poll_id: str, question: str) -> None:
    rows = get_results(poll_id)
    total = sum(int(row["votes"]) for row in rows)
    st.metric("总票数", total)
    if total == 0:
        st.caption("还没有人投票，快来投出第一票。")
        return

    top_row = max(rows, key=lambda row: int(row["votes"]))
    df = pd.DataFrame(
        {
            "选项": [str(row["label"]) for row in rows],
            "票数": [int(row["votes"]) for row in rows],
        }
    )
    st.echarts_chart(
        {
            "dataset": {"source": df},
            "grid": {"left": 8, "right": 40, "top": 8, "bottom": 8, "containLabel": True},
            "xAxis": {"type": "value", "minInterval": 1},
            "yAxis": {"type": "category", "inverse": True},
            "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
            "series": [
                {
                    "type": "bar",
                    "encode": {"x": "票数", "y": "选项"},
                    "label": {"show": True, "position": "right"},
                }
            ],
        },
        height=max(200, min(60 + 24 * len(rows), 560)),
        alt=(
            f"「{question}」投票结果：{top_row['label']} 得票最多"
            f"（{int(top_row['votes'])} 票），共 {total} 票"
        ),
    )
    for row in rows:
        votes = int(row["votes"])
        share = votes / total
        st.progress(share, text=f"{row['label']} · {votes} 票（{share:.0%}）")


@st.fragment(run_every="3s")
def live_results(poll_id: str, question: str) -> None:
    _render_results(poll_id, question)


@st.fragment
def final_results(poll_id: str, question: str) -> None:
    _render_results(poll_id, question)


def _change_qq() -> None:
    st.session_state.pop("voter_qq", None)
    st.session_state.pop("vote_flash", None)
    for key in [
        key
        for key in st.session_state
        if str(key).startswith("selected_option_")
    ]:
        st.session_state.pop(key, None)


st.title("投票")

voter_qq: str | None = None
if "voter_qq" in st.session_state:
    saved_qq = normalize_qq(str(st.session_state.voter_qq))
    if is_valid_qq(saved_qq):
        voter_qq = saved_qq
    else:
        st.session_state.pop("voter_qq", None)

if voter_qq is None:
    st.info(
        "请输入你的 QQ 号作为投票凭据。每个 QQ 号只能投一票，投票后会记录 QQ 号和所选选项。",
        icon=":material/badge:",
    )
    with st.form("voter_qq_form", border=True):
        entered = st.text_input(
            "QQ 号",
            max_chars=11,
            placeholder="例如：123456789",
            key="voter_qq_input",
        )
        entered_clicked = st.form_submit_button(
            "进入投票",
            type="primary",
            icon=":material/login:",
            key="voter_qq_submit",
        )
    if entered_clicked:
        normalized = normalize_qq(entered)
        if is_valid_qq(normalized):
            st.session_state["voter_qq"] = normalized
            st.rerun()
        else:
            st.error(
                "QQ 号格式不正确，请输入 5–11 位数字（不能以 0 开头）。",
                icon=":material/error:",
            )
    st.stop()

with st.container(horizontal=True, vertical_alignment="center"):
    st.caption(f"当前 QQ 号：**{voter_qq}**")
    st.button(
        "更换 QQ 号",
        icon=":material/logout:",
        on_click=_change_qq,
        key="change_qq",
    )

flash = st.session_state.pop("vote_flash", None)
if flash is not None:
    level, message = flash
    if level == "success":
        st.success(message, icon=":material/check_circle:")
    else:
        st.error(message, icon=":material/error:")

all_polls = list_polls()
polls = [
    poll
    for poll in all_polls
    if str(poll["question"]).strip() and int(poll["option_count"]) == OPTION_COUNT
]
if not polls:
    st.info(
        "暂时没有可参与的投票，请稍后再来，或联系管理员。",
        icon=":material/how_to_vote:",
    )
    st.stop()

poll = polls[0]
poll_id = str(poll["id"])
question = str(poll["question"])
is_closed = bool(poll["is_closed"])
option_rows = get_options(poll_id)
label_by_id = {str(row["id"]): str(row["label"]) for row in option_rows}

# Enlarge only the 8 option buttons (scoped to their generated st-key classes).
option_selectors = ", ".join(
    f".st-key-option_{index} button" for index in range(OPTION_COUNT)
)
st.html(
    f"""
    <style>
    {option_selectors} {{
        min-height: 4.5rem;
        padding: 1rem 1.25rem;
        font-size: 1.25rem;
        font-weight: 600;
        line-height: 1.35;
        white-space: normal;
        text-align: center;
    }}
    </style>
    """
)

with st.container(border=True):
    st.subheader(question)
    st.caption("已结束 · 结果不再变化" if is_closed else "进行中 · 每个 QQ 号一票")

    if is_closed:
        st.info("该投票已结束，以下为最终结果。", icon=":material/lock:")
    else:
        existing_option = get_user_vote(poll_id, voter_qq)
        selected_key = f"selected_option_{poll_id}"
        if existing_option is not None:
            st.session_state.pop(selected_key, None)
            chosen_label = label_by_id.get(str(existing_option), "已投的选项")
            st.success(
                f"QQ 号 **{voter_qq}** 已投票：**{chosen_label}**（每个 QQ 号只能投一票）",
                icon=":material/check_circle:",
            )
        elif len(option_rows) != OPTION_COUNT:
            st.warning("这个投票当前没有 8 个有效选项，请联系管理员。")
        else:
            selected_id = st.session_state.get(selected_key)
            if selected_id not in label_by_id:
                selected_id = None
                st.session_state.pop(selected_key, None)

            columns = st.columns(2, gap="medium")
            for index, row in enumerate(option_rows):
                option_id = str(row["id"])
                option_label = str(row["label"])
                is_selected = option_id == selected_id
                option_description = str(row.get("description") or "").strip()
                with columns[index % 2]:
                    if st.button(
                        option_label,
                        key=f"option_{index}",
                        width="stretch",
                        type="primary" if is_selected else "secondary",
                        icon=":material/check_circle:" if is_selected else None,
                    ):
                        st.session_state[selected_key] = option_id
                        st.rerun()
                    if option_description:
                        st.caption(option_description)

            selected_label = (
                label_by_id.get(str(selected_id)) if selected_id is not None else None
            )
            if selected_label:
                st.caption(
                    f"已选择：**{selected_label}**。确认无误后点击「确认投票」，提交后不能修改。"
                )
            else:
                st.caption("请点击上方一个大选项进行选择，每个 QQ 号只能投一票。")

            confirm_clicked = st.button(
                "确认投票",
                key="confirm_vote",
                type="primary",
                icon=":material/how_to_vote:",
                disabled=selected_label is None,
                width="stretch",
            )
            if confirm_clicked and selected_id is not None:
                result = cast_vote(poll_id, str(selected_id), voter_qq)
                if result == "ok":
                    st.session_state.pop(selected_key, None)
                    st.session_state["vote_flash"] = ("success", "投票成功，感谢参与！")
                    st.rerun()
                elif result == "already":
                    st.session_state.pop(selected_key, None)
                    st.session_state["vote_flash"] = (
                        "error",
                        f"QQ 号 {voter_qq} 已经投过票了，每个 QQ 号只能投一票。",
                    )
                    st.rerun()
                elif result == "closed":
                    st.session_state["vote_flash"] = (
                        "error",
                        "投票刚刚已结束，无法提交。",
                    )
                    st.rerun()
                else:
                    st.error("投票无效，请刷新页面后重试。", icon=":material/error:")

with st.container(border=True):
    st.subheader("最终结果" if is_closed else "实时结果")
    if is_closed:
        final_results(poll_id, question)
    else:
        live_results(poll_id, question)
