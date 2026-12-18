"""Ollama 后端：NDJSON 流式解析；公网部署走代理 Token 鉴权。"""
from __future__ import annotations

from collections.abc import Iterator

from config.llm_schemas import LLMChunk, LLMParams
from config.settings import TIMEOUT_PING, TIMEOUT_STREAM
from core.errors import LLMError

from . import stream_utils
from .base import BaseLLMClient


class OllamaClient(BaseLLMClient):
    def _url(self) -> str:
        if not self.base_url:
            raise LLMError("config", "未配置 Ollama 地址（需 HTTPS 与 Token）")
        return self.base_url.rstrip("/") + "/api/chat"

    def _headers(self) -> dict:
        headers = {"Content-Type": "application/json"}
        if self.credential:
            headers["Authorization"] = f"Bearer {self.credential}"
        return headers

    def test_connection(self) -> None:
        if not self.model:
            raise LLMError("config", "未填写模型名称")
        stream_utils.ping_request(
            self._url(),
            {"model": self.model, "messages": [{"role": "user", "content": "ping"}],
             "stream": False, "options": {"num_predict": 1}},
            self._headers(),
            TIMEOUT_PING,
        )

    def stream_chat(self, messages: list[dict], params: LLMParams,
                    cancelled=lambda: False) -> Iterator[LLMChunk]:
        if not self.model:
            raise LLMError("config", "未填写模型名称")
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": True,
            "options": {
                "temperature": params.temperature,
                "top_p": params.top_p,
                "num_predict": params.max_tokens,  # 参数映射
            },
        }
        yield from stream_utils.stream_request(
            self._url(), payload, self._headers(), TIMEOUT_STREAM,
            cancelled, stream_utils.parse_ndjson,
        )
