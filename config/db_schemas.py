"""数据库 DTO：ORM 与前端/LLM 模型分离，避免混用。"""
from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ORMDTO(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class ProfileDTO(ORMDTO):
    id: uuid.UUID
    name: str
    grade: str
    subject: str
    level: str
    weaknesses: str
    goals: str
    preferences: str
    portrait_text: str
    portrait_status: str


class ConfigDTO(ORMDTO):
    retrieval_enabled: bool
    retrieval_mode: str
    backend: str
    base_url: str
    model: str
    temperature: float
    top_p: float
    max_tokens: int


class SessionDTO(ORMDTO):
    id: uuid.UUID
    title: str
    profile_id: uuid.UUID | None
    created_at: datetime


class MessageDTO(ORMDTO):
    role: str
    content: str
    sources: dict
    created_at: datetime
