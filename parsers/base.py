"""解析器接口：返回带位置信息的文本块。"""
from __future__ import annotations

from abc import ABC, abstractmethod


class BaseParser(ABC):
    @abstractmethod
    def extract(self, data: bytes, filename: str) -> list[tuple[str, str]]:
        """返回 [(text, loc)]；loc 用于来源标记（页码/段落号）。"""
