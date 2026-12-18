"""档案服务：CRUD + 画像生成容错（失败不影响档案保存）。"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from config.llm_schemas import LLMParams
from config.settings import PROFILE_CHAR_BUDGET
from core.errors import LLMError, NotFoundError
from core.logging import log
from db.models import Profile
from db.repositories import profile_repo
from llm import prompts
from llm.factory import build_client


def list_profiles(db: Session, user_id: uuid.UUID) -> list[Profile]:
    return profile_repo.list_for_user(db, user_id)


def get_profile(db: Session, user_id: uuid.UUID, profile_id: uuid.UUID) -> Profile:
    profile = profile_repo.get(db, user_id, profile_id)
    if profile is None:
        raise NotFoundError()
    return profile


def save_profile(db: Session, user_id: uuid.UUID, data: dict, profile_id: uuid.UUID | None = None) -> Profile:
    if profile_id:
        profile = get_profile(db, user_id, profile_id)
        profile_repo.update(db, profile, **data)
        return profile
    return profile_repo.create(db, user_id, **data)


def delete_profile(db: Session, user_id: uuid.UUID, profile_id: uuid.UUID) -> None:
    profile_repo.delete(db, get_profile(db, user_id, profile_id))


def profile_summary(profile: Profile) -> str:
    """画像优先；无画像时用结构化字段拼摘要，受字符预算约束。"""
    if profile.portrait_text:
        return profile.portrait_text[:PROFILE_CHAR_BUDGET]
    parts = [
        f"年级：{profile.grade}", f"学科：{profile.subject}", f"水平：{profile.level}",
        f"薄弱点：{profile.weaknesses}", f"目标：{profile.goals}", f"偏好：{profile.preferences}",
    ]
    return "；".join(p for p in parts if p.split("：", 1)[-1])[:PROFILE_CHAR_BUDGET]


def generate_portrait(db: Session, profile: Profile, cfg, credential: str) -> tuple[bool, str]:
    """生成失败返回 (False, 友好提示)，由页面显示重试按钮。"""
    client = build_client(cfg.backend, cfg.base_url, cfg.model, credential)
    payload = {
        "name": profile.name, "grade": profile.grade, "subject": profile.subject,
        "level": profile.level, "weaknesses": profile.weaknesses,
        "goals": profile.goals, "preferences": profile.preferences,
    }
    messages = [
        {"role": "system", "content": "你是学情分析助手，只输出画像报告正文。"},
        {"role": "user", "content": prompts.build_portrait_prompt(payload)},
    ]
    collected: list[str] = []
    try:
        for chunk in client.stream_chat(messages, LLMParams(max_tokens=600)):
            if chunk.finish_reason == "cancelled":
                return False, "生成已中断。"
            if chunk.delta:
                collected.append(chunk.delta)
        text = "".join(collected).strip()
        if not text:
            return False, "模型未返回内容，请稍后重试。"
        profile_repo.update(
            db, profile, portrait_text=text, portrait_status="ready",
            portrait_updated_at=datetime.now(timezone.utc),
        )
        return True, "画像已生成。"
    except LLMError as exc:
        profile_repo.update(db, profile, portrait_status="failed")
        log.warning("portrait failed code=%s profile=%s", exc.code, profile.id)
        return False, exc.friendly
    except Exception as exc:
        profile_repo.update(db, profile, portrait_status="failed")
        log.warning("portrait failed type=%s", type(exc).__name__)
        return False, "画像生成失败，档案已保存，可稍后重试。"
