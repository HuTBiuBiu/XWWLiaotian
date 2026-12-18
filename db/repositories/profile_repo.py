"""学情档案仓储：所有查询强制 user_id，参数化绑定。"""
from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from db.models import Profile


def list_for_user(session: Session, user_id: uuid.UUID) -> list[Profile]:
    return list(
        session.scalars(
            select(Profile).where(Profile.user_id == user_id).order_by(Profile.created_at.desc())
        )
    )


def get(session: Session, user_id: uuid.UUID, profile_id: uuid.UUID) -> Profile | None:
    """双条件查询：伪造他人 profile_id 一律返回 None。"""
    return session.scalar(
        select(Profile).where(Profile.id == profile_id, Profile.user_id == user_id)
    )


def create(session: Session, user_id: uuid.UUID, **fields) -> Profile:
    profile = Profile(user_id=user_id, **fields)
    session.add(profile)
    session.flush()
    return profile


def update(session: Session, profile: Profile, **fields) -> None:
    for key, value in fields.items():
        if hasattr(profile, key):
            setattr(profile, key, value)


def delete(session: Session, profile: Profile) -> None:
    session.delete(profile)
