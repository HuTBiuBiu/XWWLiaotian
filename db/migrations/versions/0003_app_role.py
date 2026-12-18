"""创建应用运行角色 app_user 并授权。

Neon 默认 owner 带 BYPASSRLS，会绕过 RLS；应用事务切换到无该属性的 app_user 后策略才生效。
本迁移幂等，可在新库与已有库重复执行。
"""
from __future__ import annotations

from alembic import op
from sqlalchemy import text

revision = "0003_app_role"
down_revision = "0002_fix_shared_rls"
branch_labels = None
depends_on = None

APP_ROLE = "app_user"
TABLES = (
    "users", "profiles", "documents", "chunks", "chat_sessions", "messages",
    "user_config", "auth_attempts", "upload_quota", "llm_quota", "audit_log",
)


def upgrade() -> None:
    conn = op.get_bind()
    exists = conn.execute(
        text("SELECT 1 FROM pg_roles WHERE rolname = :r"), {"r": APP_ROLE}
    ).scalar()
    if not exists:
        conn.execute(text(f"CREATE ROLE {APP_ROLE} NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE"))
    # 允许连接角色 SET LOCAL ROLE 到 app_user（幂等）。
    current_role = conn.execute(text("SELECT current_user")).scalar()
    if current_role and current_role != APP_ROLE:
        conn.execute(text(f"GRANT {APP_ROLE} TO {current_role}"))
    for table in TABLES:
        conn.execute(text(f"GRANT SELECT, INSERT, UPDATE, DELETE ON {table} TO {APP_ROLE}"))
    conn.execute(text(f"GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO {APP_ROLE}"))


def downgrade() -> None:
    conn = op.get_bind()
    for table in TABLES:
        conn.execute(text(f"REVOKE ALL ON {table} FROM {APP_ROLE}"))
    conn.execute(text(f"DROP ROLE IF EXISTS {APP_ROLE}"))
