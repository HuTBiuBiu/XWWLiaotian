"""LLM 请求/响应模型：两类后端统一结构体。"""
from __future__ import annotations

from pydantic import BaseModel, Field


class LLMMessage(BaseModel):
    role: str
    content: str


class LLMParams(BaseModel):
    temperature: float = 0.3
    top_p: float = 0.9
    max_tokens: int = 1024


class LLMRequest(BaseModel):
    messages: list[LLMMessage]
    params: LLMParams
    stream: bool = True


class LLMChunk(BaseModel):
    """统一流式增量：上层只认 delta / finish_reason。"""

    delta: str = ""
    finish_reason: str | None = None


class LLMErrorData(BaseModel):
    code: str
    message: str = ""
    retryable: bool = False


class LLMUsage(BaseModel):
    prompt_tokens: int = 0
    completion_tokens: int = Field(default=0, ge=0)
