"""核心越权测试：跨用户读、管理员读业务表、学生写共享语料。"""
from __future__ import annotations

import uuid

import pytest
from sqlalchemy import text

from db.repositories import document_repo, profile_repo, user_repo
from db.rls import session_for, system_session


def test_rls_isolation(database_url: str) -> None:
    suffix = uuid.uuid4().hex[:8]
    with system_session() as db:
        u1 = user_repo.create(db, f"stu1_{suffix}", "x", "student")
        u2 = user_repo.create(db, f"stu2_{suffix}", "x", "student")
        admin = user_repo.create(db, f"adm_{suffix}", "x", "admin")
        ids = (u1.id, u2.id, admin.id)

    try:
        with session_for(ids[0], "student") as db:
            profile = profile_repo.create(db, ids[0], name="甲")
            pid = profile.id

        with session_for(ids[1], "student") as db:
            assert profile_repo.get(db, ids[1], pid) is None
            assert profile_repo.list_for_user(db, ids[1]) == []

        with session_for(ids[2], "admin") as db:
            assert profile_repo.list_for_user(db, ids[2]) == []

        with pytest.raises(Exception):
            with session_for(ids[0], "student") as db:
                document_repo.create(db, "x.pdf", "hash", ids[0])
                db.flush()  # RLS WITH CHECK 在 flush 时触发

        with session_for(ids[2], "admin") as db:
            doc = document_repo.create(db, "ok.pdf", "hash", ids[2])
            db.flush()
            assert doc.id is not None
    finally:
        with system_session() as db:
            db.execute(
                text("DELETE FROM users WHERE id IN (:a, :b, :c)"),
                {"a": str(ids[0]), "b": str(ids[1]), "c": str(ids[2])},
            )
