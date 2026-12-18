"""后端工厂：手动选择，绝不自动降级。新增后端在此注册即可。"""
from __future__ import annotations

from core.errors import LLMError

from .base import BaseLLMClient
from .ollama import OllamaClient
from .openai_compat import OpenAICompatibleClient

_REGISTRY = {
    "openai_compatible": OpenAICompatibleClient,
    "ollama": OllamaClient,
}


def build_client(backend: str, base_url: str, model: str, credential: str = "") -> BaseLLMClient:
    cls = _REGISTRY.get(backend)
    if cls is None:
        raise LLMError("config", f"未知后端：{backend}")
    return cls(base_url=base_url, model=model, credential=credential)
