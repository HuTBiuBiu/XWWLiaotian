"""文本分片与 jieba 分词；失败时回退到简单滑窗。"""
from __future__ import annotations

import re

from config.settings import CHUNK_OVERLAP, CHUNK_SIZE

_CJK = re.compile(r"[\u4e00-\u9fffA-Za-z0-9]+")


def tokenize(text: str) -> str:
    """生成用于 tsvector 的分词串（空格分隔，供简单配置使用）。"""
    try:
        import jieba

        words = [w.strip() for w in jieba.lcut(text) if w.strip() and _CJK.fullmatch(w)]
    except ImportError:
        words = re.findall(r"[\u4e00-\u9fff]|[A-Za-z0-9]+", text)
    return " ".join(w for w in words if len(w) > 1 or w.isdigit())


def split_text(blocks: list[tuple[str, str]]) -> list[dict]:
    """按字符滑窗分片，保留来源 loc。"""
    chunks: list[dict] = []
    index = 0
    for text, loc in blocks:
        start = 0
        while start < len(text):
            piece = text[start:start + CHUNK_SIZE].strip()
            if piece:
                chunks.append(
                    {"content": piece, "tokens": tokenize(piece), "chunk_index": index, "loc": loc}
                )
                index += 1
            if start + CHUNK_SIZE >= len(text):
                break
            start += CHUNK_SIZE - CHUNK_OVERLAP
    return chunks
