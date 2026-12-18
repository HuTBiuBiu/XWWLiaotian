"""OpenAI 兼容后端：SSE 流式解析。"""
from __future__ import annotations

from collections.abc import Iterator

from config.llm_schemas import LLMChunk, LLMParams
from config.settings import TIMEOUT_PING, TIMEOUT_STREAM
from core.errors import LLMError

from . import stream_utils
from .base import BaseLLMClient


class OpenAICompatibleClient(BaseLLMClient):
    def _url(self) -> str:
        if not self.base_url:
            raise LLMError("config", "未配置 API 地址")
        suffix = "/chat/completions"
        if self.base_url.endswith("/v1"):
            return self.base_url + suffix
        if self.base_url.endswith("/chat/completions"):
            return self.base_url
        return self.base_url + "/v1" + suffix

    def _headers(self) -> dict:
        if not self.credential:
            raise LLMError("auth_401", "未填写 API Key")
        return {"Authorization": f"Bearer {self.credential}", "Content-Type": "application/json"}

    def test_connection(self) -> None:
        if not self.model:
            raise LLMError("config", "未填写模型名称")
        stream_utils.ping_request(
            self._url(),
            {"model": self.model, "messages": [{"role": "user", "content": "ping"}],
             "max_tokens": 1, "stream": False},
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
            "temperature": params.temperature,
            "top_p": params.top_p,
            "max_tokens": params.max_tokens,
            "stream": True,
        }
        yield from stream_utils.stream_request(
            self._url(), payload, self._headers(), TIMEOUT_STREAM,
            cancelled, stream_utils.parse_sse,
        )
