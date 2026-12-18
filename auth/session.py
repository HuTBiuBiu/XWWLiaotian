"""会话内状态：只存认证态与瞬时 UI 标志；业务状态一律从 Postgres 读取。"""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

import streamlit as st

from config.settings import SESSION_ABS_HOURS, SESSION_IDLE_MINUTES
from db.repositories import user_repo
from db.rls import system_session

AUTH_KEYS = (
    "auth_user_id", "auth_role", "auth_version", "login_at", "last_seen",
    "stored_auth_version", "chat_stop", "profile_switch_dialog", "pending_profile_id",
)


def init_state() -> None:
    for key in AUTH_KEYS:
        if key not in st.session_state:
            if key == "auth_role":
                st.session_state[key] = ""
            elif key in ("auth_user_id", "pending_profile_id"):
                st.session_state[key] = None
            elif key in ("auth_version", "stored_auth_version"):
                st.session_state[key] = 0
            elif key == "chat_stop":
                st.session_state[key] = False
            elif key == "profile_switch_dialog":
                st.session_state[key] = False
            else:
                st.session_state[key] = None


def set_login(user_id: uuid.UUID, role: str, auth_version: int) -> None:
    now = datetime.now(timezone.utc)
    st.session_state.auth_user_id = str(user_id)
    st.session_state.auth_role = role
    st.session_state.auth_version = auth_version
    st.session_state.stored_auth_version = auth_version
    st.session_state.login_at = now
    st.session_state.last_seen = now
    st.session_state.chat_stop = False


def clear_login() -> None:
    for key in ("auth_user_id", "auth_role", "auth_version", "stored_auth_version",
                "login_at", "last_seen", "chat_stop"):
        if key in st.session_state:
            del st.session_state[key]
    init_state()


def current_uid() -> uuid.UUID | None:
    raw = st.session_state.get("auth_user_id")
    if not raw:
        return None
    try:
        return uuid.UUID(str(raw))
    except ValueError:
        return None


def current_role() -> str:
    return st.session_state.get("auth_role", "") or ""


def validate_session() -> bool:
    """每次 rerun 校验：超时 + auth_version 与数据库一致。"""
    uid = current_uid()
    if uid is None:
        return False
    now = datetime.now(timezone.utc)
    last_seen = st.session_state.get("last_seen")
    login_at = st.session_state.get("login_at")
    if not isinstance(last_seen, datetime) or not isinstance(login_at, datetime):
        return False
    if now - last_seen > timedelta(minutes=SESSION_IDLE_MINUTES):
        clear_login()
        return False
    if now - login_at > timedelta(hours=SESSION_ABS_HOURS):
        clear_login()
        return False
    try:
        with system_session() as session:
            user = user_repo.get(session, uid)
        if user is None or not user.active or user.auth_version != st.session_state.auth_version:
            clear_login()
            return False
    except Exception:
        # 数据库暂时不可用时保留已登录态，但由页面提示，不直接崩溃。
        return True
    st.session_state.last_seen = now
    return True
