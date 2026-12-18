"""Streamlit 入口：登录门、全局风险横幅、角色导航与全局异常兜底。"""
from __future__ import annotations

import streamlit as st

from auth.provider import ensure_bootstrap_admin, gate, logout
from auth.session import current_role
from core.errors import DatabaseError, friendly_message
from core.logging import log
from core.ui import db_session, get_config
from db.engine import get_engine, is_initialized

st.set_page_config(page_title="学生学情辅导", page_icon="📘", layout="wide")

BANNER_API = (
    "数据外传提示：当前使用【用户自带线上 API】。提问、学情画像摘要与课程资料片段将发送至"
    "你配置的第三方服务，请勿输入身份证、手机号等敏感个人信息。"
)
BANNER_OLLAMA = (
    "数据外传提示：当前使用【Ollama】。请求将发送至你指定的 Ollama 服务地址；"
    "若部署在公网，请确认已启用 HTTPS 与代理 Token 鉴权。"
)


def _display_backend() -> str:
    try:
        with db_session() as db:
            cfg = get_config(db)
            label = "ollama" if cfg.backend == "ollama" else "api"
        return label
    except Exception:
        return "api"


def _check_database() -> None:
    """启动自检：连接或迁移缺失时给出明确指引，不抛出裸 ProgrammingError。"""
    try:
        get_engine()
        if not is_initialized():
            st.error(
                "数据库尚未初始化：未找到 users 表。请在 Streamlit Cloud 使用的同一个 Neon 数据库上"
                "执行 `alembic upgrade head`（Git 仓库推送后 CI 会自动执行；确认 CI 的 DATABASE_URL "
                "与 App Secrets 中的是同一个库）。"
            )
            st.stop()
    except DatabaseError as exc:
        st.error(exc.friendly)
        st.stop()
    except Exception as exc:
        st.error("无法连接数据库，请检查 App Secrets 中的 DATABASE_URL 与 Neon 连接白名单。")
        log.warning("db check failed: %s %s", type(exc).__name__, str(exc)[:200])
        st.stop()


def main() -> None:
    _check_database()
    try:
        ensure_bootstrap_admin()
    except Exception as exc:
        log.warning("bootstrap failed: %s %s", type(exc).__name__, str(exc)[:200])

    if not gate():
        st.stop()

    backend = _display_backend()
    st.warning(BANNER_OLLAMA if backend == "ollama" else BANNER_API)

    with st.sidebar:
        st.caption(f"已登录 · {current_role()}")
        if st.button("退出登录", key="logout_btn"):
            logout()
            st.rerun()

    pages = [
        st.Page("pages/1_学情档案.py", title="学情档案", icon=":material/person:"),
        st.Page("pages/2_资料库.py", title="资料库", icon=":material/menu_book:"),
        st.Page("pages/3_对话.py", title="对话", icon=":material/chat:"),
        st.Page("pages/4_设置.py", title="设置", icon=":material/settings:"),
    ]
    if current_role() == "admin":
        pages.append(st.Page("pages/5_管理后台.py", title="管理后台", icon=":material/admin_panel_settings:"))
    navigation = st.navigation(pages)
    navigation.run()


try:
    main()
except Exception as exc:
    st.error(friendly_message(exc))
    log.error("unhandled UI error: %s %s", type(exc).__name__, str(exc)[:200])
