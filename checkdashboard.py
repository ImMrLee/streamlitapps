# -*- coding: utf-8 -*-
"""
实时打卡信息看板（Streamlit）
- 使用前必须输入 MySQL 凭证登录
- 只读，且只查询 checkin_db.checkin_test 表
"""
from __future__ import annotations

import io
import time
from datetime import date, datetime, timedelta

import pandas as pd
import pymysql
import streamlit as st

st.set_page_config(
    page_title="实时打卡信息看板",
    page_icon="📍",
    layout="wide",
    initial_sidebar_state="expanded",
)

TABLE = "checkin_test"
ALLOWED_DB = "checkin_db"

# 只允许查询的字段，防止任何意外拼接
COLUMNS = [
    "id",
    "user_name",
    "phone_number",
    "age",
    "gender",
    "checkin_time",
    "latitude",
    "longitude",
    "city",
    "address",
    "created_at",
    "emergency_contact",
]


# --------------------------------------------------------------------------
# 数据库（只读）
# --------------------------------------------------------------------------
def connect(cfg: dict):
    return pymysql.connect(
        host=cfg["host"],
        port=int(cfg["port"]),
        user=cfg["user"],
        password=cfg["password"],
        database=cfg["database"],
        charset="utf8mb4",
        connect_timeout=8,
        read_timeout=20,
        write_timeout=20,
        autocommit=True,
        cursorclass=pymysql.cursors.DictCursor,
    )


def check_login(cfg: dict) -> tuple[bool, str]:
    """校验凭证，并确认数据库中存在 checkin_test 表。"""
    if cfg["database"] != ALLOWED_DB:
        return False, f"本看板只允许访问 `{ALLOWED_DB}` 数据库"
    if not cfg["host"] or not cfg["user"]:
        return False, "请填写主机地址和用户名"
    try:
        conn = connect(cfg)
    except Exception as e:  # noqa: BLE001
        return False, f"连接失败：{e}"
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT COUNT(*) AS n FROM information_schema.tables "
                "WHERE table_schema=%s AND table_name=%s",
                (ALLOWED_DB, TABLE),
            )
            if cur.fetchone()["n"] == 0:
                return False, f"数据库 `{ALLOWED_DB}` 中不存在 `{TABLE}` 表"
            # 确认是只读账号还是可写账号（仅提示，不修改权限）
            cur.execute("SELECT CURRENT_USER() AS u")
            cfg["current_user"] = cur.fetchone()["u"]
    except Exception as e:  # noqa: BLE001
        return False, f"校验失败：{e}"
    finally:
        conn.close()
    return True, "ok"


def query_df(cfg: dict, sql: str, params: tuple = ()) -> pd.DataFrame:
    """所有查询统一走这里：只允许 SELECT，只允许访问 checkin_test。"""
    s = sql.strip().lower()
    if not s.startswith("select"):
        raise ValueError("只允许 SELECT 查询")
    if TABLE not in sql:
        raise ValueError("只允许查询 checkin_test 表")
    for kw in ("insert", "update", "delete", "drop", "alter", "truncate", "create", "grant", "replace"):
        if f" {kw} " in f" {s} ":
            raise ValueError("只读看板禁止写操作")
    conn = connect(cfg)
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            rows = cur.fetchall()
        return pd.DataFrame(rows)
    finally:
        conn.close()


def load_all(cfg: dict) -> pd.DataFrame:
    cols = ", ".join(f"`{c}`" for c in COLUMNS)
    return query_df(cfg, f"SELECT {cols} FROM `{TABLE}` ORDER BY `checkin_time` DESC, `id` DESC")


# --------------------------------------------------------------------------
# 工具函数
# --------------------------------------------------------------------------
def mask_name(name) -> str:
    if not name:
        return "—"
    s = str(name)
    return s[0] + "*" * (len(s) - 1) if len(s) > 1 else s


def mask_phone(phone) -> str:
    if not phone:
        return "—"
    s = str(phone)
    return s[:3] + "****" + s[-4:] if len(s) >= 7 else s


def to_local_datetime(series: pd.Series) -> pd.Series:
    return pd.to_datetime(series, errors="coerce")


def logout():
    for k in ("cfg", "login_time", "login_user"):
        st.session_state.pop(k, None)


# --------------------------------------------------------------------------
# 登录页
# --------------------------------------------------------------------------
def render_login():
    st.title("📍 实时打卡信息看板")
    st.caption("重点人员动态管理系统 · 只读查看 checkin_test 实时打卡记录")
    st.info(
        "使用前请输入 MySQL 凭证。本工具**只读**，且只能查询 "
        "`checkin_db.checkin_test` 表，不会修改任何数据。",
        icon="🔐",
    )
    with st.form("login", border=True):
        st.subheader("SQL 凭证登录")
        c1, c2 = st.columns([3, 1])
        with c1:
            host = st.text_input("主机地址", value="124.223.118.98", help="云服务器公网 IP 或域名")
        with c2:
            port = st.number_input("端口", min_value=1, max_value=65535, value=3306, step=1)
        c3, c4 = st.columns(2)
        with c3:
            database = st.text_input("数据库", value=ALLOWED_DB, disabled=True)
        with c4:
            user = st.text_input("用户名", value="", placeholder="MySQL 用户名")
        password = st.text_input("密码", type="password", value="", placeholder="MySQL 密码")
        submitted = st.form_submit_button("登录", type="primary", width="stretch")

    if submitted:
        cfg = {
            "host": host.strip(),
            "port": int(port),
            "database": ALLOWED_DB,
            "user": user.strip(),
            "password": password,
        }
        with st.spinner("正在验证数据库连接…"):
            ok, msg = check_login(cfg)
        if ok:
            st.session_state["cfg"] = cfg
            st.session_state["login_time"] = time.time()
            st.session_state["login_user"] = cfg["current_user"]
            st.rerun()
        else:
            st.error(msg)
    st.caption("提示：凭证仅保存在当前浏览器会话内存中，关闭标签页即失效，不会写入磁盘。")


# --------------------------------------------------------------------------
# 数据看板
# --------------------------------------------------------------------------
def render_dashboard():
    cfg = st.session_state["cfg"]

    # ---------- 侧边栏：连接信息 / 筛选 / 设置 ----------
    with st.sidebar:
        st.header("连接信息")
        st.success(f"已连接 `{cfg['host']}:{cfg['port']}`\n\n数据库 `{cfg['database']}` · 表 `{TABLE}`", icon="✅")
        st.caption(f"当前账号：`{st.session_state.get('login_user', cfg['user'])}`")
        auto = st.toggle("自动刷新", value=True, help="开启后每 5 秒重新查询 checkin_test")
        st.divider()
        st.header("筛选")
        keyword = st.text_input("关键词", placeholder="姓名 / 手机号 / 城市 / 地址", value="")
        date_range = st.date_input(
            "打卡日期范围",
            value=None,
            help="不填则展示全部记录；选择起止日期后只统计和展示该范围",
        )
        desensitize = st.toggle("姓名 / 手机号脱敏", value=False, help="投屏或分享时建议开启")
        st.divider()
        if st.button("退出登录", width="stretch", icon="🚪"):
            logout()
            st.rerun()
        st.caption(f"登录时间：{datetime.fromtimestamp(st.session_state['login_time']).strftime('%Y-%m-%d %H:%M:%S')}")

    # ---------- 读取数据（自动刷新片段） ----------
    refresh_interval = "5s" if auto else None

    @st.fragment(run_every=refresh_interval)
    def panel():
        try:
            df = load_all(cfg)
        except Exception as e:  # noqa: BLE001
            st.error(f"查询失败：{e}")
            st.caption("如为连接中断，请重新登录。")
            return

        now = datetime.now()
        if not df.empty:
            df["checkin_time"] = to_local_datetime(df["checkin_time"])
            df["created_at"] = to_local_datetime(df["created_at"])
            df["_date"] = df["checkin_time"].dt.date

        # ----- 顶部指标 -----
        today = date.today()
        today_df = df[df["_date"] == today] if not df.empty else df
        m1, m2, m3, m4, m5 = st.columns(5)
        m1.metric("累计打卡记录", f"{len(df):,}")
        m2.metric("打卡人数", f"{df['phone_number'].nunique() if not df.empty else 0:,}")
        m3.metric("有记录天数", f"{df['_date'].nunique() if not df.empty else 0:,}")
        m4.metric("今日打卡", f"{len(today_df):,}", delta=f"今日 {today_df['phone_number'].nunique()} 人" if not today_df.empty else None)
        latest = df["checkin_time"].max() if not df.empty else None
        m5.metric("最近打卡时间", latest.strftime("%m-%d %H:%M:%S") if pd.notna(latest) else "—")

        if df.empty:
            st.warning("checkin_test 表中暂无数据")
            return

        # ----- 筛选 -----
        view = df.copy()
        if keyword.strip():
            kw = keyword.strip()
            mask = (
                view["user_name"].fillna("").astype(str).str.contains(kw, case=False, na=False)
                | view["phone_number"].fillna("").astype(str).str.contains(kw, case=False, na=False)
                | view["city"].fillna("").astype(str).str.contains(kw, case=False, na=False)
                | view["address"].fillna("").astype(str).str.contains(kw, case=False, na=False)
            )
            view = view[mask]

        if isinstance(date_range, (tuple, list)) and len(date_range) == 2:
            d0, d1 = date_range
            view = view[(view["_date"] >= d0) & (view["_date"] <= d1)]
        elif isinstance(date_range, (tuple, list)) and len(date_range) == 1:
            view = view[view["_date"] >= date_range[0]]

        cities = sorted([c for c in df["city"].dropna().unique().tolist() if str(c).strip()])
        with st.sidebar:
            picked_cities = st.multiselect("城市", options=cities, default=[])
        if picked_cities:
            view = view[view["city"].isin(picked_cities)]

        st.caption(
            f"最近刷新：{now.strftime('%Y-%m-%d %H:%M:%S')} · 自动刷新：{'每 5 秒' if auto else '关闭'} · "
            f"筛选后 {len(view):,} / {len(df):,} 条"
        )

        # ----- 图表 -----
        c1, c2 = st.columns([3, 2])
        with c1:
            with st.container(border=True):
                st.markdown("**打卡趋势**")
                trend = view.copy()
                if trend.empty:
                    st.caption("所选范围内暂无数据")
                else:
                    span_days = (trend["_date"].max() - trend["_date"].min()).days
                    if span_days <= 45:
                        daily = trend.groupby("_date").size().reset_index(name="次数")
                        daily["日期"] = pd.to_datetime(daily["_date"]).dt.strftime("%m-%d")
                        st.bar_chart(daily, x="日期", y="次数", height=260, color="#38bdf8")
                    else:
                        monthly = trend.assign(月份=trend["checkin_time"].dt.strftime("%Y-%m")).groupby("月份").size().reset_index(name="次数")
                        st.bar_chart(monthly, x="月份", y="次数", height=260, color="#38bdf8")
        with c2:
            port = st.number_input("端口", min_value=1, max_value=65535, value=3306, step=1)
        c3, c4 = st.columns(2)
        with c3:
            database = st.text_input("数据库", value=ALLOWED_DB, disabled=True)
        with c4:
            user = st.text_input("用户名", value="", placeholder="MySQL 用户名")
        password = st.text_input("密码", type="password", value="", placeholder="MySQL 密码")
        submitted = st.form_submit_button("登录", type="primary", width="stretch")

    if submitted:
        cfg = {
            "host": host.strip(),
            "port": int(port),
            "database": ALLOWED_DB,
            "user": user.strip(),
            "password": password,
        }
        with st.spinner("正在验证数据库连接…"):
            ok, msg = check_login(cfg)
        if ok:
            st.session_state["cfg"] = cfg
            st.session_state["login_time"] = time.time()
            st.session_state["login_user"] = cfg["current_user"]
            st.rerun()
        else:
            st.error(msg)
    st.caption("提示：凭证仅保存在当前浏览器会话内存中，关闭标签页即失效，不会写入磁盘。")


# --------------------------------------------------------------------------
# 数据看板
# --------------------------------------------------------------------------
def render_dashboard():
    cfg = st.session_state["cfg"]

    # ---------- 侧边栏：连接信息 / 筛选 / 设置 ----------
    with st.sidebar:
        st.header("连接信息")
        st.success(f"已连接 `{cfg['host']}:{cfg['port']}`\n\n数据库 `{cfg['database']}` · 表 `{TABLE}`", icon="✅")
        st.caption(f"当前账号：`{st.session_state.get('login_user', cfg['user'])}`")
        auto = st.toggle("自动刷新", value=True, help="开启后每 5 秒重新查询 checkin_test")
        st.divider()
        st.header("筛选")
        keyword = st.text_input("关键词", placeholder="姓名 / 手机号 / 城市 / 地址", value="")
        date_range = st.date_input(
            "打卡日期范围",
            value=None,
            help="不填则展示全部记录；选择起止日期后只统计和展示该范围",
        )
        desensitize = st.toggle("姓名 / 手机号脱敏", value=False, help="投屏或分享时建议开启")
        st.divider()
        if st.button("退出登录", width="stretch", icon="🚪"):
            logout()
            st.rerun()
        st.caption(f"登录时间：{datetime.fromtimestamp(st.session_state['login_time']).strftime('%Y-%m-%d %H:%M:%S')}")

    # ---------- 读取数据（自动刷新片段） ----------
    refresh_interval = "5s" if auto else None

    @st.fragment(run_every=refresh_interval)
    def panel():
        try:
            df = load_all(cfg)
        except Exception as e:  # noqa: BLE001
            st.error(f"查询失败：{e}")
            st.caption("如为连接中断，请重新登录。")
            return

        now = datetime.now()
        if not df.empty:
            df["checkin_time"] = to_local_datetime(df["checkin_time"])
            df["created_at"] = to_local_datetime(df["created_at"])
            df["_date"] = df["checkin_time"].dt.date

        # ----- 顶部指标 -----
        today = date.today()
        today_df = df[df["_date"] == today] if not df.empty else df
        m1, m2, m3, m4, m5 = st.columns(5)
        m1.metric("累计打卡记录", f"{len(df):,}")
        m2.metric("打卡人数", f"{df['phone_number'].nunique() if not df.empty else 0:,}")
        m3.metric("有记录天数", f"{df['_date'].nunique() if not df.empty else 0:,}")
        m4.metric("今日打卡", f"{len(today_df):,}", delta=f"今日 {today_df['phone_number'].nunique()} 人" if not today_df.empty else None)
        latest = df["checkin_time"].max() if not df.empty else None
        m5.metric("最近打卡时间", latest.strftime("%m-%d %H:%M:%S") if pd.notna(latest) else "—")

        if df.empty:
            st.warning("checkin_test 表中暂无数据")
            return

        # ----- 筛选 -----
        view = df.copy()
        if keyword.strip():
            kw = keyword.strip()
            mask = (
                view["user_name"].fillna("").astype(str).str.contains(kw, case=False, na=False)
                | view["phone_number"].fillna("").astype(str).str.contains(kw, case=False, na=False)
                | view["city"].fillna("").astype(str).str.contains(kw, case=False, na=False)
                | view["address"].fillna("").astype(str).str.contains(kw, case=False, na=False)
            )
            view = view[mask]

        if isinstance(date_range, (tuple, list)) and len(date_range) == 2:
            d0, d1 = date_range
            view = view[(view["_date"] >= d0) & (view["_date"] <= d1)]
        elif isinstance(date_range, (tuple, list)) and len(date_range) == 1:
            view = view[view["_date"] >= date_range[0]]

        cities = sorted([c for c in df["city"].dropna().unique().tolist() if str(c).strip()])
        with st.sidebar:
            picked_cities = st.multiselect("城市", options=cities, default=[])
        if picked_cities:
            view = view[view["city"].isin(picked_cities)]

        st.caption(
            f"最近刷新：{now.strftime('%Y-%m-%d %H:%M:%S')} · 自动刷新：{'每 5 秒' if auto else '关闭'} · "
            f"筛选后 {len(view):,} / {len(df):,} 条"
        )

        # ----- 图表 -----
        c1, c2 = st.columns([3, 2])
        with c1:
            with st.container(border=True):
                st.markdown("**每日打卡次数**（近 30 天）")
                trend = view[view["_date"] >= (today - timedelta(days=29))]
                if trend.empty:
                    st.caption("所选范围内暂无数据")
                else:
                    daily = trend.groupby("_date").size().reset_index(name="次数")
                    daily["_date"] = pd.to_datetime(daily["_date"])
                    full_idx = pd.date_range(today - timedelta(days=29), today, freq="D")
                    daily = daily.set_index("_date").reindex(full_idx, fill_value=0).rename_axis("日期").reset_index()
                    st.bar_chart(daily, x="日期", y="次数", height=260, color="#38bdf8")
        with c2:
            with st.container(border=True):
                st.markdown("**打卡城市分布**")
                if view.empty:
                    st.caption("所选范围内暂无数据")
                else:
                    city_counts = (
                        view.assign(city=view["city"].fillna("未记录").replace("", "未记录"))
                        .groupby("city")
                        .size()
                        .sort_values(ascending=False)
                        .reset_index(name="次数")
                    )
                    st.bar_chart(city_counts, x="city", y="次数", horizontal=True, height=260, color="#a78bfa")

        # ----- 数据表 -----
        st.markdown("### 实时打卡记录")
        show = view.copy()
        if desensitize:
            show["user_name"] = show["user_name"].map(mask_name)
            show["phone_number"] = show["phone_number"].map(mask_phone)
            show["emergency_contact"] = show["emergency_contact"].map(mask_phone)

        table_df = pd.DataFrame(
            {
                "ID": show["id"],
                "姓名": show["user_name"],
                "手机号": show["phone_number"],
                "年龄": show["age"],
                "性别": show["gender"],
                "打卡时间": show["checkin_time"].dt.strftime("%Y-%m-%d %H:%M:%S"),
                "城市": show["city"].fillna("—"),
                "地址": show["address"].fillna("—"),
                "纬度": show["latitude"],
                "经度": show["longitude"],
                "紧急联系人": show["emergency_contact"].fillna("—"),
                "入库时间": show["created_at"].dt.strftime("%Y-%m-%d %H:%M:%S"),
            }
        )

        page_size = st.selectbox("每页显示", [10, 20, 50, 100], index=1, key="page_size")
        total_pages = max(1, (len(table_df) + page_size - 1) // page_size)
        if st.session_state.get("page_no", 1) > total_pages:
            st.session_state["page_no"] = total_pages
        page = st.number_input("页码", min_value=1, max_value=total_pages, value=1, step=1, key="page_no")
        start = (int(page) - 1) * page_size
        st.dataframe(
            table_df.iloc[start : start + page_size],
            width="stretch",
            hide_index=True,
            height=min(720, 44 + 35 * min(page_size, max(1, len(table_df) - start)) + 40),
            column_config={
                "ID": st.column_config.NumberColumn(width="small"),
                "打卡时间": st.column_config.TextColumn(width="medium"),
                "地址": st.column_config.TextColumn(width="large"),
            },
        )
        st.caption(f"第 {page} / {total_pages} 页 · 共 {len(table_df):,} 条")

        # ----- 导出 -----
        csv = table_df.to_csv(index=False).encode("utf-8-sig")
        st.download_button(
            "⬇️ 导出当前筛选结果 CSV",
            data=csv,
            file_name=f"checkin_test_{now.strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv",
        )

    panel()


# --------------------------------------------------------------------------
if "cfg" not in st.session_state:
    render_login()
else:
    render_dashboard()
