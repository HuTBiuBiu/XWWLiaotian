"""统一 LLM 客户端接口：新增后端只需实现此类并在 factory 注册。"""
from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterator

from config.llm_schemas import LLMChunk, LLMParams


class BaseLLMClient(ABC):
    def __init__(self, base_url: str, model: str, credential: str = ""):
        self.base_url = (base_url or "").rstrip("/")
        self.model = model
        self.credential = credential  # 仅内存，不落盘

    @abstractmethod
    def test_connection(self) -> None:
        """轻量 ping：短超时、1 token，验证可达与鉴权。失败抛 LLMError。"""

    @abstractmethod
    def stream_chat(
        self, messages: list[dict], params: LLMParams, cancelled=lambda: False
    ) -> Iterator[LLMChunk]:
        """统一流式返回；捕获取消信号后安全终止，不继续消费 token。"""
