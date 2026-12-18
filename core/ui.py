"""UI 公共工具：DB 会话上下文、错误展示、内存凭据。"""
from __future__ import annotations

from contextlib import contextmanager

import streamlit as st

from auth.session import current_role, current_uid
from db.models import UserConfig
from db.repositories import config_repo
from db.rls import session_for

from .errors import AppError, friendly_message
from .logging import log


@contextmanager
def db_session(role: str | None = None):
    with session_for(current_uid(), role or current_role()) as session:
        yield session


def get_config(session) -> UserConfig:
    return config_repo.get_or_create(session, current_uid())


def credential(backend: str) -> str:
    """密钥只在会话内存，不落盘。"""
    key = "api_key" if backend == "openai_compatible" else "ollama_token"
    return str(st.session_state.get(key, "") or "")


def fail(exc: Exception) -> None:
    st.error(friendly_message(exc))
    if not isinstance(exc, AppError):
        log.error("unexpected error type=%s", type(exc).__name__)
