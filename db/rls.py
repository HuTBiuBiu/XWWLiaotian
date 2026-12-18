"""事务上下文：在事务最开始注入 RLS 变量，先于任何业务查询。"""
from __future__ import annotations

from contextlib import contextmanager

from sqlalchemy import text
from sqlalchemy.orm import Session

from config.settings import APP_ROLE

from .engine import get_engine


@contextmanager
def session_for(user_id, role: str = "student"):
    """开启事务并立即切换应用角色，注入 app.current_user_id / app.current_role。"""
    with Session(get_engine()) as session:
        with session.begin():
            # Neon 默认 owner 带 BYPASSRLS；切到普通角色让 RLS 真正生效。
            # 角色名来自配置常量，非用户输入，安全。
            if APP_ROLE and APP_ROLE.lower() != "none":
                session.execute(text(f"SET LOCAL ROLE {APP_ROLE}"))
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
