"""共享资料仓储：全局可读，写入由 RLS 限制为 admin。"""
from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from db.models import Document


def list_all(session: Session) -> list[Document]:
    return list(session.scalars(select(Document).order_by(Document.created_at.desc())))


def get(session: Session, document_id: uuid.UUID) -> Document | None:
    return session.get(Document, document_id)


def create(session: Session, filename: str, file_hash: str, admin_id: uuid.UUID, **extra) -> Document:
    doc = Document(filename=filename, file_hash=file_hash, uploaded_by=admin_id, **extra)
    session.add(doc)
    session.flush()
    return doc


def mark_failed(session: Session, doc: Document, reason: str) -> None:
    doc.status = "parse_failed"
    doc.fail_reason = reason[:500]


def delete(session: Session, doc: Document) -> None:
    session.delete(doc)  # chunks 通过 FK ON DELETE CASCADE 清理


def count_recent_by_admin(session: Session, admin_id: uuid.UUID, since) -> int:
    return int(
        session.scalar(
            select(func.count(Document.id)).where(
                Document.uploaded_by == admin_id, Document.created_at >= since
            )
        )
        or 0
    )
