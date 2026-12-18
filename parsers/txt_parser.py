"""TXT 解析：utf-8 优先，charset-normalizer / gb18030 兜底。"""
from __future__ import annotations

from core.errors import ParseError

from .base import BaseParser


class TxtParser(BaseParser):
    def extract(self, data: bytes, filename: str = "") -> list[tuple[str, str]]:
        if not data:
            raise ParseError("文件为空。")
        text = ""
        for encoding in ("utf-8-sig", "utf-8", "gb18030"):
            try:
                text = data.decode(encoding)
                break
            except UnicodeDecodeError:
                continue
        if not text:
            try:
                from charset_normalizer import from_bytes

                best = from_bytes(data).best()
                text = str(best) if best else ""
            except Exception:
                pass
        if not text.strip():
            raise ParseError("TXT 文件没有可读取的文字内容。")
        return [(text, "正文")]
