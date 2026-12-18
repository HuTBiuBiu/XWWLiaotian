"""事务上下文：在事务最开始注入 RLS 变量，先于任何业务查询。"""
from __future__ import annotations

from contextlib import contextmanager

from sqlalchemy import text
from sqlalchemy.orm import Session

from .engine import get_engine


@contextmanager
def session_for(user_id, role: str = "student"):
    """开启事务并立即设置 app.current_user_id / app.current_role。"""
    with Session(get_engine()) as session:
        with session.begin():
            session.execute(
                text("SELECT set_config('app.current_user_id', :v, true)"),
                {"v": str(user_id) if user_id else ""},
            )
            session.execute(
                text("SELECT set_config('app.current_role', :v, true)"),
                {"v": role},
            )
            yield session


def system_session():
    """登录/引导等无需用户上下文的操作，仅允许访问 users/audit 等运营表。"""
    return session_for("", "system")
