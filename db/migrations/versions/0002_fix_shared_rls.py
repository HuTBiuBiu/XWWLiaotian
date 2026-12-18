"""修正 RLS：1) 共享语料写策略按命令拆分；2) 强制 RLS 使表所有者也受约束。

Neon 应用连接角色通常是表所有者，PostgreSQL 默认表所有者绕过 RLS，
必须 ALTER TABLE ... FORCE ROW LEVEL SECURITY 才能让策略真正生效。
"""
from __future__ import annotations

from alembic import op

revision = "0002_fix_shared_rls"
down_revision = "0001_initial"
branch_labels = None
depends_on = None

UID_EXPR = "NULLIF(current_setting('app.current_user_id', true), '')::uuid"
ROLE_EXPR = "NULLIF(current_setting('app.current_role', true), '')"

ALL_TABLES = (
    "users", "profiles", "documents", "chunks", "chat_sessions", "messages",
    "user_config", "auth_attempts", "upload_quota", "llm_quota", "audit_log",
)


def upgrade() -> None:
    # 1) 共享语料：移除旧的 FOR ALL 写策略，按命令拆分，避免 SELECT 策略抵消 WITH CHECK。
    for table in ("documents", "chunks"):
        op.execute(f"DROP POLICY IF EXISTS {table}_admin_write ON {table}")
        op.execute(f"DROP POLICY IF EXISTS {table}_read ON {table}")
        op.execute(
            f"CREATE POLICY {table}_read ON {table} FOR SELECT "
            f"USING ({UID_EXPR} IS NOT NULL)"
        )
        op.execute(
            f"CREATE POLICY {table}_insert ON {table} FOR INSERT TO PUBLIC "
            f"WITH CHECK (current_setting('app.current_role', true) = 'admin')"
        )
        op.execute(
            f"CREATE POLICY {table}_update ON {table} FOR UPDATE TO PUBLIC "
            f"USING (current_setting('app.current_role', true) = 'admin') "
            f"WITH CHECK (current_setting('app.current_role', true) = 'admin')"
        )
        op.execute(
            f"CREATE POLICY {table}_delete ON {table} FOR DELETE TO PUBLIC "
            f"USING (current_setting('app.current_role', true) = 'admin')"
        )

    # 2) 所有业务表强制 RLS（含表所有者）。
    for table in ALL_TABLES:
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")


def downgrade() -> None:
    for table in ALL_TABLES:
        op.execute(f"ALTER TABLE {table} NO FORCE ROW LEVEL SECURITY")
    for table in ("documents", "chunks"):
        op.execute(f"DROP POLICY IF EXISTS {table}_insert ON {table}")
        op.execute(f"DROP POLICY IF EXISTS {table}_update ON {table}")
        op.execute(f"DROP POLICY IF EXISTS {table}_delete ON {table}")
        op.execute(
            f"CREATE POLICY {table}_admin_write ON {table} FOR ALL "
            f"USING ({ROLE_EXPR} = 'admin') WITH CHECK ({ROLE_EXPR} = 'admin')"
        )
