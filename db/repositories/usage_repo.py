"""三类独立限流与用量：登录爆破 / 文档上传 / LLM 调用，计数器互不共用。"""
from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from config.settings import (
    LLM_CALLS_PER_DAY,
    LLM_TOKENS_PER_DAY,
    LOGIN_LOCK_MINUTES,
    LOGIN_MAX_FAILS,
    UPLOAD_LIMIT_PER_HOUR,
)
from core.errors import RateLimitError
from db.models import AuthAttempt, LlmQuota, UploadQuota

from . import document_repo


def record_login_attempt(session: Session, username: str, success: bool, ip_hash: str = "") -> None:
    session.add(AuthAttempt(username=username, ip_hash=ip_hash, success=success))


def check_login_lock(session: Session, username: str) -> None:
    since = datetime.now(timezone.utc) - timedelta(minutes=LOGIN_LOCK_MINUTES)
    fails = int(
        session.scalar(
            select(func.count(AuthAttempt.id)).where(
                AuthAttempt.username == username,
                AuthAttempt.success.is_(False),
                AuthAttempt.created_at >= since,
            )
        )
        or 0
    )
    if fails >= LOGIN_MAX_FAILS:
        raise RateLimitError(friendly=f"连续登录失败次数过多，请 {LOGIN_LOCK_MINUTES} 分钟后再试。")


def check_upload_quota(session: Session, admin_id: uuid.UUID) -> None:
    since = datetime.now(timezone.utc) - timedelta(hours=1)
    count = document_repo.count_recent_by_admin(session, admin_id, since)
    if count >= UPLOAD_LIMIT_PER_HOUR:
        raise RateLimitError(friendly=f"每小时最多上传 {UPLOAD_LIMIT_PER_HOUR} 份文档，请稍后再试。")


def record_upload(session: Session, admin_id: uuid.UUID) -> None:
    session.add(UploadQuota(admin_id=admin_id))


def _today_quota(session: Session, user_id: uuid.UUID) -> LlmQuota:
    today = date.today()
    quota = session.scalar(
        select(LlmQuota).where(LlmQuota.user_id == user_id, LlmQuota.day == today)
    )
    if quota is None:
        quota = LlmQuota(user_id=user_id, day=today, calls=0, tokens=0)
        session.add(quota)
        session.flush()
    return quota


def check_llm_quota(session: Session, user_id: uuid.UUID) -> None:
    quota = _today_quota(session, user_id)
    if quota.calls >= LLM_CALLS_PER_DAY or quota.tokens >= LLM_TOKENS_PER_DAY:
        raise RateLimitError(friendly="今日模型调用额度已用完，请明天再试。")


def consume_llm(session: Session, user_id: uuid.UUID, tokens: int = 1) -> None:
    quota = _today_quota(session, user_id)
    quota.calls += 1
    quota.tokens += max(0, tokens)
