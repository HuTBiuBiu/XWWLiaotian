"""审计日志：记录认证与管理操作，不记录密码、文档全文与对话内容。"""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from db.models import AuditLog


def write(session: Session, action: str, actor_id: uuid.UUID | None = None,
          target_user_id: uuid.UUID | None = None, detail: dict | None = None) -> None:
    session.add(
        AuditLog(
            action=action,
            actor_id=actor_id,
            target_user_id=target_user_id,
            detail=detail or {},
        )
    )


def list_recent(session: Session, limit: int = 100) -> list[AuditLog]:
    from sqlalchemy import select
    return list(
        session.scalars(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit))
    )
