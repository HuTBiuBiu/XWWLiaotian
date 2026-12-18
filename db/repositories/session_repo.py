"""会话仓储：会话与消息严格按 user_id 隔离。"""
from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from db.models import ChatSession, Message


def list_for_user(session: Session, user_id: uuid.UUID) -> list[ChatSession]:
    return list(
        session.scalars(
            select(ChatSession)
            .where(ChatSession.user_id == user_id)
            .order_by(ChatSession.created_at.desc())
        )
    )


def get(session: Session, user_id: uuid.UUID, session_id: uuid.UUID) -> ChatSession | None:
    return session.scalar(
        select(ChatSession).where(ChatSession.id == session_id, ChatSession.user_id == user_id)
    )


def create(session: Session, user_id: uuid.UUID, title: str = "新会话", profile_id=None) -> ChatSession:
    obj = ChatSession(user_id=user_id, title=title, profile_id=profile_id)
    session.add(obj)
    session.flush()
    return obj


def delete(session: Session, obj: ChatSession) -> None:
    session.delete(obj)


def clear_messages(session: Session, session_id: uuid.UUID) -> None:
    session.query(Message).filter(Message.session_id == session_id).delete()


def set_profile(session: Session, obj: ChatSession, profile_id: uuid.UUID | None) -> None:
    obj.profile_id = profile_id


def list_messages(session: Session, session_id: uuid.UUID, limit: int | None = None) -> list[Message]:
    stmt = select(Message).where(Message.session_id == session_id).order_by(Message.created_at.asc())
    if limit:
        stmt = stmt.limit(limit)
    return list(session.scalars(stmt))


def append_message(session: Session, user_id: uuid.UUID, session_id: uuid.UUID,
                   role: str, content: str, sources: dict | None = None) -> Message:
    msg = Message(
        user_id=user_id, session_id=session_id, role=role, content=content, sources=sources or {}
    )
    session.add(msg)
    session.flush()
    return msg
