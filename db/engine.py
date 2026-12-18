"""数据库引擎单例：优先用 Streamlit cache_resource，测试环境用模块级单例。"""
from __future__ import annotations

from sqlalchemy import create_engine, inspect

from config.settings import DATABASE_URL
from core.errors import DatabaseError

_engine = None


def _create_engine():
    global _engine
    if _engine is None:
        if not DATABASE_URL:
            raise DatabaseError("DATABASE_URL 未配置，请在 App Secrets 中设置。")
        _engine = create_engine(
            DATABASE_URL, pool_pre_ping=True, pool_size=5, max_overflow=5, future=True
        )
    return _engine


get_engine = _create_engine
try:
    import streamlit as st

    if hasattr(st, "cache_resource"):
        get_engine = st.cache_resource(show_spinner=False)(_create_engine)
except Exception:  # 非 Streamlit 环境
    pass


def table_names() -> set[str]:
    """返回数据库中已存在的表名，用于启动自检。"""
    engine = get_engine()
    with engine.connect() as conn:
        return set(inspect(conn).get_table_names())


def is_initialized() -> bool:
    """至少具备 users 表才视为已迁移。"""
    return "users" in table_names()
