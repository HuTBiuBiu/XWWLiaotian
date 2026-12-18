"""初始迁移：全部业务表 + RLS 策略 + FTS/GIN 索引（新库自动具备权限策略）。"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None

UID = sa.Uuid
TS = sa.DateTime(timezone=True)
JSONB = postgresql.JSONB
UID_EXPR = "NULLIF(current_setting('app.current_user_id', true), '')::uuid"
ROLE_EXPR = "NULLIF(current_setting('app.current_role', true), '')"


def _policies(table: str, owner_col: str = "user_id") -> None:
    op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
    op.execute(
        f"CREATE POLICY {table}_owner ON {table} FOR ALL "
        f"USING ({owner_col} = {UID_EXPR}) "
        f"WITH CHECK ({owner_col} = {UID_EXPR})"
    )


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", UID, primary_key=True),
        sa.Column("username", sa.String(64), nullable=False, unique=True, index=True),
        sa.Column("password_hash", sa.Text, nullable=False),
        sa.Column("role", sa.String(16), nullable=False, server_default="student"),
        sa.Column("active", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.Column("auth_version", sa.Integer, nullable=False, server_default="0"),
        sa.Column("created_at", TS, nullable=False),
    )
    op.create_table(
        "profiles",
        sa.Column("id", UID, primary_key=True),
        sa.Column("user_id", UID, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("name", sa.String(64), nullable=False),
        sa.Column("grade", sa.String(32), server_default=""),
        sa.Column("subject", sa.String(64), server_default=""),
        sa.Column("level", sa.String(32), server_default=""),
        sa.Column("weaknesses", sa.Text, server_default=""),
        sa.Column("goals", sa.Text, server_default=""),
        sa.Column("preferences", sa.Text, server_default=""),
        sa.Column("portrait_text", sa.Text, server_default=""),
        sa.Column("portrait_status", sa.String(16), server_default="none"),
        sa.Column("portrait_updated_at", TS, nullable=True),
        sa.Column("created_at", TS, nullable=False),
    )
    op.create_table(
        "documents",
        sa.Column("id", UID, primary_key=True),
        sa.Column("filename", sa.String(255), nullable=False),
        sa.Column("file_hash", sa.String(64), server_default=""),
        sa.Column("uploaded_by", UID, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("status", sa.String(16), server_default="ready"),
        sa.Column("fail_reason", sa.Text, server_default=""),
        sa.Column("chunk_count", sa.Integer, server_default="0"),
        sa.Column("created_at", TS, nullable=False),
    )
    op.create_table(
        "chunks",
        sa.Column("id", UID, primary_key=True),
        sa.Column("document_id", UID, sa.ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("chunk_index", sa.Integer, server_default="0"),
        sa.Column("content", sa.Text, nullable=False),
        sa.Column("tokens", sa.Text, server_default=""),
        sa.Column("search_vector", postgresql.TSVECTOR, nullable=True),
        sa.Column("loc", sa.String(64), server_default=""),
        sa.Column("created_at", TS, nullable=False),
    )
    op.execute("CREATE INDEX ix_chunks_search_vector ON chunks USING GIN (search_vector)")
    op.create_table(
        "chat_sessions",
        sa.Column("id", UID, primary_key=True),
        sa.Column("user_id", UID, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("title", sa.String(128), server_default="新会话"),
        sa.Column("profile_id", UID, sa.ForeignKey("profiles.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", TS, nullable=False),
    )
    op.create_table(
        "messages",
        sa.Column("id", UID, primary_key=True),
        sa.Column("session_id", UID, sa.ForeignKey("chat_sessions.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("user_id", UID, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("role", sa.String(16), nullable=False),
        sa.Column("content", sa.Text, nullable=False),
        sa.Column("sources", JSONB, server_default="{}"),
        sa.Column("created_at", TS, nullable=False),
    )
    op.create_table(
        "user_config",
        sa.Column("user_id", UID, sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("retrieval_enabled", sa.Boolean, server_default=sa.true()),
        sa.Column("retrieval_mode", sa.String(16), server_default="keyword"),
        sa.Column("backend", sa.String(32), server_default="openai_compatible"),
        sa.Column("base_url", sa.Text, server_default=""),
        sa.Column("model", sa.String(128), server_default=""),
        sa.Column("temperature", sa.Float, server_default="0.3"),
        sa.Column("top_p", sa.Float, server_default="0.9"),
        sa.Column("max_tokens", sa.Integer, server_default="1024"),
        sa.Column("updated_at", TS, nullable=True),
    )
    op.create_table(
        "auth_attempts",
        sa.Column("id", UID, primary_key=True),
        sa.Column("username", sa.String(64), nullable=False, index=True),
        sa.Column("ip_hash", sa.String(64), server_default=""),
        sa.Column("success", sa.Boolean, server_default=sa.false()),
        sa.Column("created_at", TS, nullable=False),
    )
    op.create_table(
        "upload_quota",
        sa.Column("id", UID, primary_key=True),
        sa.Column("admin_id", UID, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("created_at", TS, nullable=False),
    )
    op.create_table(
        "llm_quota",
        sa.Column("id", UID, primary_key=True),
        sa.Column("user_id", UID, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("day", sa.Date, nullable=False),
        sa.Column("calls", sa.Integer, server_default="0"),
        sa.Column("tokens", sa.Integer, server_default="0"),
        sa.Column("created_at", TS, nullable=False),
    )
    op.create_unique_constraint("uq_llm_quota_user_day", "llm_quota", ["user_id", "day"])
    op.create_table(
        "audit_log",
        sa.Column("id", UID, primary_key=True),
        sa.Column("actor_id", UID, nullable=True),
        sa.Column("target_user_id", UID, nullable=True),
        sa.Column("action", sa.String(64), nullable=False, index=True),
        sa.Column("detail", JSONB, server_default="{}"),
        sa.Column("created_at", TS, nullable=False),
    )

    # ---- RLS：用户私有表 ----
    for table in ("profiles", "chat_sessions", "messages", "user_config", "llm_quota"):
        _policies(table)

    # ---- RLS：上传配额（仅 admin）----
    op.execute("ALTER TABLE upload_quota ENABLE ROW LEVEL SECURITY")
    op.execute(
        f"CREATE POLICY upload_quota_admin ON upload_quota FOR ALL "
        f"USING (admin_id = {UID_EXPR} AND {ROLE_EXPR} = 'admin') "
        f"WITH CHECK (admin_id = {UID_EXPR} AND {ROLE_EXPR} = 'admin')"
    )

    # ---- RLS：共享语料（登录可读，admin 可写）----
    # 完整写策略与 FORCE ROW LEVEL SECURITY 在 0002 迁移中统一处理。
    for table in ("documents", "chunks"):
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(
            f"CREATE POLICY {table}_read ON {table} FOR SELECT "
            f"USING ({UID_EXPR} IS NOT NULL)"
        )
        op.execute(
            f"CREATE POLICY {table}_admin_write ON {table} FOR ALL "
            f"USING ({ROLE_EXPR} = 'admin') WITH CHECK ({ROLE_EXPR} = 'admin')"
        )

    # ---- RLS：运营表（本人或 admin/system）----
    op.execute("ALTER TABLE users ENABLE ROW LEVEL SECURITY")
    op.execute(
        f"CREATE POLICY users_self ON users FOR SELECT "
        f"USING (id = {UID_EXPR} OR {ROLE_EXPR} IN ('admin', 'system'))"
    )
    op.execute(
        f"CREATE POLICY users_self_update ON users FOR UPDATE "
        f"USING (id = {UID_EXPR} OR {ROLE_EXPR} IN ('admin', 'system')) "
        f"WITH CHECK (id = {UID_EXPR} OR {ROLE_EXPR} IN ('admin', 'system'))"
    )
    op.execute(
        f"CREATE POLICY users_admin_insert ON users FOR INSERT "
        f"WITH CHECK ({ROLE_EXPR} IN ('admin', 'system'))"
    )
    op.execute("ALTER TABLE auth_attempts ENABLE ROW LEVEL SECURITY")
    op.execute(
        f"CREATE POLICY auth_attempts_service ON auth_attempts FOR ALL "
        f"USING ({ROLE_EXPR} IN ('admin', 'system')) "
        f"WITH CHECK ({ROLE_EXPR} IN ('admin', 'system'))"
    )
    op.execute("ALTER TABLE audit_log ENABLE ROW LEVEL SECURITY")
    op.execute(
        f"CREATE POLICY audit_log_read ON audit_log FOR SELECT "
        f"USING ({ROLE_EXPR} IN ('admin', 'system'))"
    )
    op.execute(
        f"CREATE POLICY audit_log_write ON audit_log FOR INSERT "
        f"WITH CHECK ({ROLE_EXPR} <> '')"
    )


def downgrade() -> None:
    for table in (
        "audit_log", "llm_quota", "upload_quota", "auth_attempts", "user_config",
        "messages", "chat_sessions", "chunks", "documents", "profiles", "users",
    ):
        op.execute(f"DROP TABLE IF EXISTS {table} CASCADE")
