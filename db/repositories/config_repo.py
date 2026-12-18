"""用户个人配置仓储：状态以 Postgres 为准，不依赖 widget。"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from db.models import UserConfig


def get_or_create(session: Session, user_id: uuid.UUID) -> UserConfig:
    cfg = session.get(UserConfig, user_id)
    if cfg is None:
        cfg = UserConfig(user_id=user_id)
        session.add(cfg)
        session.flush()
    return cfg


def update(session: Session, cfg: UserConfig, **fields) -> None:
    for key, value in fields.items():
        if hasattr(cfg, key):
            setattr(cfg, key, value)
    cfg.updated_at = datetime.now(timezone.utc)
