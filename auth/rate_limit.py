"""登录爆破限流的会话层封装（计数器在 Postgres，三类限流互不共用）。"""
from __future__ import annotations

import hashlib

import streamlit as st

from db.repositories import usage_repo
from db.rls import system_session


def client_hash() -> str:
    """仅在可用时取请求头做哈希，不保存原始 IP。"""
    try:
        headers = st.context.headers
        raw = headers.get("X-Forwarded-For", "") or headers.get("Host", "")
    except Exception:
        raw = ""
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def check_login(username: str) -> None:
    with system_session() as session:
        usage_repo.check_login_lock(session, username)


def record_login(username: str, success: bool) -> None:
    with system_session() as session:
        usage_repo.record_attempt(session, username, client_hash(), success)
