"""LLM 适配器：SSE / NDJSON 解析与异常映射。"""
from __future__ import annotations

import httpx
import pytest

from config.llm_schemas import LLMChunk
from core.errors import LLMError
from llm import stream_utils


class _Response:
    status_code = 200

    def __init__(self, lines: list[str]):
        self._lines = lines

    def iter_lines(self):
        return iter(self._lines)


def test_parse_sse():
    lines = [
        "data: {\"choices\":[{\"delta\":{\"content\":\"你\"},\"finish_reason\":null}]}",
        "data: {\"choices\":[{\"delta\":{\"content\":\"好\"},\"finish_reason\":\"stop\"}]}",
        "data: [DONE]",
    ]
    chunks = list(stream_utils.parse_sse(_Response(lines)))
    assert "".join(c.delta for c in chunks) == "你好"
    assert chunks[-1].finish_reason == "stop"


def test_parse_ndjson():
    lines = [
        '{"message":{"content":"你"},"done":false}',
        '{"message":{"content":"好"},"done":true,"done_reason":"stop"}',
    ]
    chunks = list(stream_utils.parse_ndjson(_Response(lines)))
    assert "".join(c.delta for c in chunks) == "你好"
    assert chunks[-1].finish_reason == "stop"


@pytest.mark.parametrize(
    "status,code",
    [(401, "auth_401"), (404, "model_not_found"), (429, "rate_429"), (500, "network")],
)
def test_map_status(status, code):
    assert stream_utils.map_status(status) == code


def test_timeout_mapped(monkeypatch):
    def fake_stream(*args, **kwargs):
        raise httpx.TimeoutException("timeout", request=httpx.Request("POST", "http://local"))

    monkeypatch.setattr(stream_utils.httpx, "stream", fake_stream)
    with pytest.raises(LLMError) as exc:
        list(stream_utils.stream_request(
            "http://local", {}, {}, 1.0, lambda: False, stream_utils.parse_sse
        ))
    assert exc.value.code == "timeout"


def test_cancelled_stops_stream(monkeypatch):
    def parser(_response):
        yield LLMChunk(delta="a")
        yield LLMChunk(delta="b")

    class _Ctx:
        def __enter__(self):
            return _Response([])

        def __exit__(self, *args):
            return False

    monkeypatch.setattr(stream_utils.httpx, "stream", lambda *a, **k: _Ctx())
    chunks = list(stream_utils.stream_request(
        "http://local", {}, {}, 1.0, lambda: True, parser
    ))
    assert chunks == [LLMChunk(finish_reason="cancelled")]
