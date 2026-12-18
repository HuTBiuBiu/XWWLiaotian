"""认证：密码复杂度与哈希校验。"""
from __future__ import annotations

from auth.password import hash_password, password_errors, verify_password


def test_password_policy():
    assert password_errors("Abcdef1!gh") == []
    assert any("长度" in e for e in password_errors("short"))
    assert any("弱密码" in e for e in password_errors("password"))


def test_hash_and_verify():
    stored = hash_password("Student@2026")
    assert stored != "Student@2026"
    assert verify_password("Student@2026", stored)
    assert not verify_password("Wrong@2026", stored)
