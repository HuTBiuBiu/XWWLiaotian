"""限流隔离：登录失败锁定，且三类计数器互不共用。"""
from __future__ import annotations

import uuid

import pytest
from sqlalchemy import text

from core.errors import RateLimitError
from db.repositories import usage_repo
from db.rls import system_session


def test_login_lock(database_url: str) -> None:
    username = f"lock_{uuid.uuid4().hex[:8]}"
    try:
        with system_session() as db:
            for _ in range(5):
                usage_repo.record_login_attempt(db, username, False)
        with system_session() as db:
            with pytest.raises(RateLimitError):
                usage_repo.check_login_lock(db, username)
        # 上传配额不应受登录失败影响
        with system_session() as db:
            usage_repo.check_upload_quota(db, uuid.uuid4())
    finally:
        with system_session() as db:
            db.execute(text("DELETE FROM auth_attempts WHERE username = :u"), {"u": username})
