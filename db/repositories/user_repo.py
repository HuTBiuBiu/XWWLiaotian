"""用户仓储：登录查询与管理操作（运营表，RLS 允许 system/admin）。"""
from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from db.models import User


def get_by_username(session: Session, username: str) -> User | None:
    return session.scalar(select(User).where(User.username == username))


def get(session: Session, user_id: uuid.UUID) -> User | None:
    return session.get(User, user_id)


def create(session: Session, username: str, password_hash: str, role: str = "student") -> User:
    user = User(username=username, password_hash=password_hash, role=role)
    session.add(user)
    session.flush()
    return user


def set_active(session: Session, user_id: uuid.UUID, active: bool) -> None:
    user = session.get(User, user_id)
    if user is None:
        return
    user.active = active
    user.auth_version += 1  # 立即失效所有旧会话


def set_password_hash(session: Session, user_id: uuid.UUID, password_hash: str) -> None:
    user = session.get(User, user_id)
    if user is None:
        return
    user.password_hash = password_hash
    user.auth_version += 1


def list_all(session: Session) -> list[User]:
    return list(session.scalars(select(User).order_by(User.created_at.desc())))
