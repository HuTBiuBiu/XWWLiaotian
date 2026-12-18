"""前端入参模型：字段白名单 + 参数边界，禁止敏感字段混入。"""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from .settings import PARAM_RANGES

LO, HI, DEFAULT = PARAM_RANGES["temperature"]
TP_LO, TP_HI, TP_DEFAULT = PARAM_RANGES["top_p"]
MT_LO, MT_HI, MT_DEFAULT = PARAM_RANGES["max_tokens"]


class ProfileInput(BaseModel):
    """学情档案表单：只收集业务必需字段，extra=forbid 拦截身份证/手机号等。"""

    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=64)
    grade: str = Field(default="", max_length=32)
    subject: str = Field(default="", max_length=64)
    level: str = Field(default="", max_length=32)
    weaknesses: str = Field(default="", max_length=4000)
    goals: str = Field(default="", max_length=4000)
    preferences: str = Field(default="", max_length=4000)


class ParamInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    temperature: float = Field(default=DEFAULT, ge=LO, le=HI)
    top_p: float = Field(default=TP_DEFAULT, ge=TP_LO, le=TP_HI)
    max_tokens: int = Field(default=MT_DEFAULT, ge=MT_LO, le=MT_HI)


class BackendInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    backend: str = Field(pattern="^(openai_compatible|ollama)$")
    base_url: str = Field(default="", max_length=512)
    model: str = Field(default="", max_length=128)
    retrieval_enabled: bool = True
    retrieval_mode: str = Field(default="keyword", pattern="^(keyword|semantic|hybrid)$")
