"""Argon2id 密码哈希与复杂度策略（无 argon2 时用 PBKDF2 降级，不写明文）。"""
from __future__ import annotations

import hashlib
import hmac
import re

_WEAK = {"password", "12345678", "qwertyui", "admin1234", "11111111", "abcabcabc"}


def hash_password(password: str) -> str:
    try:
        from argon2 import PasswordHasher

        return PasswordHasher(time_cost=3, memory_cost=65536, parallelism=4).hash(password)
    except ImportError:
        salt = hashlib.sha256(password.encode()).digest()[:16]
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 200_000)
        return f"pbkdf2$200000${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        if stored.startswith("pbkdf2$"):
            _, rounds, salt_hex, digest_hex = stored.split("$")
            digest = hashlib.pbkdf2_hmac(
                "sha256", password.encode(), bytes.fromhex(salt_hex), int(rounds)
            )
            return hmac.compare_digest(digest.hex(), digest_hex)
        from argon2 import PasswordHasher
        from argon2.exceptions import VerifyMismatchError

        try:
            return PasswordHasher().verify(stored, password)
        except VerifyMismatchError:
            return False
    except Exception:
        return False


def password_errors(password: str) -> list[str]:
    errors: list[str] = []
    if len(password) < 10:
        errors.append("长度至少 10 位")
    classes = sum(
        bool(pattern.search(password))
        for pattern in (re.compile(r"[a-z]"), re.compile(r"[A-Z]"), re.compile(r"\d"), re.compile(r"[^A-Za-z0-9]"))
    )
    if classes < 3:
        errors.append("至少包含小写、大写、数字、符号中的 3 类")
    if password.lower() in _WEAK:
        errors.append("不能使用常见弱密码")
    return errors
