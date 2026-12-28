# -*- coding: utf-8 -*-
"""
数据结构与算法 · 练习刷题（75题，满分375分）
运行方式：
    streamlit run ~/下载/ds_quiz_app.py

题库来源：学习通《数据结构与算法》— 考试/练习“查看详情”（paperId=493340477）
答案来源：错题集订正 + 参考解答整理（简答/程序题为参考答案，表述不唯一）
"""
import json
from pathlib import Path

import streamlit as st

BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "ds_quiz_data.json"

st.set_page_config(page_title="数据结构与算法 · 刷题", page_icon="📚", layout="wide")


@st.cache_data
def load_data():
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


QUESTIONS = load_data()
TYPES = ["全部", "填空题", "简答题", "单选题", "多选题", "判断题", "程序题"]


def md_escape(text: str) -> str:
    """转义 Markdown 特殊字符，避免题目中的 ____ 等被解析成格式。"""
    s = text.replace("\\", "\\\\")
    for ch in ["_", "*", "`", "[", "]", "#", ">", "|"]:
        s = s.replace(ch, "\\" + ch)
    return s


def show_question_text(q):
    text = q["text"]
    if q["kind"] == "code" or q["num"] in (29, 33, 75) or len(text) > 350:
        st.code(text, language=None)
    else:
        st.markdown(md_escape(text).replace("\n", "  \n"))
    if q.get("image"):
        img_path = BASE_DIR / q["image"]
        if img_path.exists():
            st.image(str(img_path), width=480)


def option_line(opt):
    return f"{opt['label']}. {opt['text']}"


def correct_text(q):
    if q["kind"] == "multi":
        return "、".join(q["correct"])
    return "、".join(q["correct"])


def show_feedback(q, chosen_labels):
    correct = set(q["correct"])
    chosen = set(chosen_labels)
    ok = chosen == correct
    if ok:
        st.success(f"✅ 回答正确！正确答案：{correct_text(q)}")
    else:
        your = "、".join(chosen_labels) if chosen_labels else "未选择"
        st.error(f"❌ 回答错误。你的选择：{your}；正确答案：{correct_text(q)}")
    st.info(f"**解析：** {q['explanation']}")


def render_choice(q, multi=False):
    num = q["num"]
    if not multi:
        labels = [option_line(o) for o in q["options"]]
        choice = st.radio(
            "请选择一个答案：",
            labels,
            index=None,
            key=f"choice_{num}",
        )
        if choice:
            chosen_label = choice.split(".", 1)[0].strip()
            show_feedback(q, [chosen_label])
        return

    st.caption("多选题：选出所有正确选项后点击“提交答案”。")
    chosen = []
    for o in q["options"]:
        if st.checkbox(option_line(o), key=f"multi_{num}_{o['label']}"):
            chosen.append(o["label"])
    if st.button("提交答案", key=f"btn_multi_{num}"):
        st.session_state[f"submitted_{num}"] = chosen
    if f"submitted_{num}" in st.session_state:
        show_feedback(q, st.session_state[f"submitted_{num}"])


def render_fill(q):
    num = q["num"]
    answers = q["answers"]
    st.caption(f"填空题：共 {len(answers)} 个空，请先自己填写，再展开下方参考答案核对。")
    n = len(answers)
    cols = st.columns(1 if n == 1 else min(n, 3))
    for i in range(n):
        with cols[i % len(cols)]:
            st.text_input(f"第 {i + 1} 空", key=f"fill_{num}_{i}", placeholder="在此填写答案")
    with st.expander("查看参考答案与解析（点击展开）", expanded=False):
        for i, ans in enumerate(answers):
            st.markdown(f"**第 {i + 1} 空：** {md_escape(ans)}")
        st.markdown(f"**解析：** {md_escape(q['explanation'])}")


def render_text(q):
    num = q["num"]
    st.text_area(
        "我的答案（先自己作答，再展开参考答案核对）：",
        key=f"text_{num}",
        height=140,
        placeholder="在此写下你的答案……",
    )
    with st.expander("查看参考答案与解析（点击展开）", expanded=False):
        st.markdown("**参考答案：**")
        ref = q["reference"]
        if any(k in ref for k in ("public class", "public static", "Queue<", "while (", "String s")):
            st.code(ref, language=None)
        else:
            st.markdown(md_escape(ref).replace("\n", "  \n"))
        st.markdown(f"**解析：** {md_escape(q['explanation'])}")


def render_code(q):
    num = q["num"]
    st.text_area(
        "我的代码（Java）：",
        key=f"code_{num}",
        height=320,
        placeholder="在此编写 Java 代码……",
    )
    with st.expander("查看参考代码与解析（点击展开）", expanded=False):
        st.markdown("**参考代码：**")
        st.code(q["reference"], language="java")
        st.markdown(f"**解析：** {md_escape(q['explanation'])}")


# ------------------------------ 侧边栏 ------------------------------
with st.sidebar:
    st.title("📚 数据结构刷题")
    st.caption("学习通《数据结构与算法》练习 · 75题 / 375分")
    st.divider()

    all_opt = ["全部题目"] + [
        f"{q['num']}. [{q['type']}] {q['text'].splitlines()[0][:18]}"
        for q in QUESTIONS
    ]
    jump = st.selectbox("跳转 / 筛选题目", all_opt, index=0, key="jump_select")

    type_filter = st.radio("按题型筛选", TYPES, index=0, key="type_filter")
    st.divider()
    if st.button("🔄 清空作答记录", use_container_width=True):
        for k in list(st.session_state.keys()):
            if k.startswith(("choice_", "multi_", "submitted_", "fill_", "text_", "code_", "btn_multi_")):
                del st.session_state[k]
        st.rerun()

    st.caption("说明：选择题/判断题选完立即判分并显示解析；填空、简答、程序题可先填答案，参考答案与解析默认折叠。")
    st.caption("题目来自学习通练习“查看详情”；答案由错题集订正与参考解答整理，简答题/程序题表述不唯一。")

# ------------------------------ 主界面 ------------------------------
st.title("数据结构与算法 · 练习刷题")
st.caption("共 75 题，满分 375 分。选择题和判断题选完立即提示正误与解析；填空、简答、程序题填写后展开折叠区核对答案。")

if jump != "全部题目":
    target_num = int(jump.split(".", 1)[0])
    selected = [q for q in QUESTIONS if q["num"] == target_num]
else:
    if type_filter == "全部":
        selected = QUESTIONS
    else:
        selected = [q for q in QUESTIONS if q["type"] == type_filter]

st.write(f"当前显示 **{len(selected)}** 题")
st.divider()

for q in selected:
    with st.container(border=True):
        st.markdown(f"### {q['num']}. {q['type']}（{q['score']} 分）")
        show_question_text(q)
        if q["kind"] == "choice":
            render_choice(q, multi=False)
        elif q["kind"] == "multi":
            render_choice(q, multi=True)
        elif q["kind"] == "fill":
            render_fill(q)
        elif q["kind"] == "text":
            render_text(q)
        elif q["kind"] == "code":
            render_code(q)

st.divider()
st.caption("Streamlit 刷题页面 · 仅供个人复习使用")
