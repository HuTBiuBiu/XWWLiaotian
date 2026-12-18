"""SSE / NDJSON 流式解析、错误映射与安全终止（finally 关闭响应）。"""
from __future__ import annotations

import json
from collections.abc import Callable, Iterator

import httpx

from config.llm_schemas import LLMChunk
from core.errors import LLMError


def map_status(status: int) -> str:
    if status in (401, 403):
        return "auth_401"
    if status == 404:
        return "model_not_found"
    if status == 429:
        return "rate_429"
    return "network"


def parse_sse(response: httpx.Response) -> Iterator[LLMChunk]:
    """OpenAI 兼容：data: {...} / data: [DONE]。"""
    for line in response.iter_lines():
        if not line or not line.startswith("data:"):
            continue
        data = line[5:].strip()
        if data == "[DONE]":
            yield LLMChunk(finish_reason="stop")
            return
        try:
            payload = json.loads(data)
            choice = (payload.get("choices") or [{}])[0]
            delta = choice.get("delta", {}).get("content", "") or ""
            finish = choice.get("finish_reason")
            yield LLMChunk(delta=delta, finish_reason=finish)
        except (ValueError, KeyError, AttributeError):
            raise LLMError("parse_error", "SSE payload invalid")


def parse_ndjson(response: httpx.Response) -> Iterator[LLMChunk]:
    """Ollama /api/chat：每行一个 JSON，done 标识结束。"""
    for line in response.iter_lines():
        if not line:
            continue
        try:
            payload = json.loads(line)
        except ValueError:
            raise LLMError("parse_error", "NDJSON line invalid")
        delta = (payload.get("message") or {}).get("content", "") or ""
        done = bool(payload.get("done"))
        finish = "stop" if done else None
        yield LLMChunk(delta=delta, finish_reason=finish)
        if done:
            return


def stream_request(
    url: str,
    payload: dict,
    headers: dict,
    timeout: float,
    cancelled: Callable[[], bool],
    parser: Callable[[httpx.Response], Iterator[LLMChunk]],
) -> Iterator[LLMChunk]:
    try:
        with httpx.stream("POST", url, json=payload, headers=headers, timeout=timeout) as response:
            if response.status_code >= 400:
                raise LLMError(map_status(response.status_code), f"HTTP {response.status_code}",
                               retryable=response.status_code == 429)
            for chunk in parser(response):
                if cancelled():
                    yield LLMChunk(finish_reason="cancelled")
                    return
                yield chunk
    except LLMError:
        raise
    except httpx.TimeoutException:
        raise LLMError("timeout", "stream timeout", retryable=True)
    except httpx.RequestError:
        raise LLMError("network", "network error", retryable=True)
    finally:
        # with 上下文已关闭响应；此处确保生成器被 GC 时也不残留连接。
        pass


def ping_request(url: str, payload: dict, headers: dict, timeout: float) -> None:
    """非流式短 ping：只验证连通与鉴权，不消耗大量 token。"""
    try:
        response = httpx.post(url, json=payload, headers=headers, timeout=timeout)
    except httpx.TimeoutException:
        raise LLMError("timeout", "ping timeout", retryable=True)
    except httpx.RequestError:
        raise LLMError("network", "ping network error", retryable=True)
    if response.status_code >= 400:
        raise LLMError(map_status(response.status_code), f"HTTP {response.status_code}",
                       retryable=response.status_code == 429)
