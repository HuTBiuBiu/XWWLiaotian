"""检索：个人开关 + 模式切换；查询表达式清洗后参数化传给 FTS。"""
from __future__ import annotations

import re

from sqlalchemy.orm import Session

from config.settings import RETRIEVAL_TOP_K
from core.logging import log
from db.repositories import chunk_repo

_SAFE = re.compile(r"[\u4e00-\u9fffA-Za-z0-9]+")


def build_query_expression(question: str) -> str:
    """jieba 分词后用 | 连接（OR），剔除不安全字符，避免 to_tsquery 语法注入。"""
    try:
        import jieba

        words = [w.strip() for w in jieba.lcut(question) if w.strip()]
    except ImportError:
        words = re.findall(r"[\u4e00-\u9fff]|[A-Za-z0-9]+", question)
    safe = [w for w in words if _SAFE.fullmatch(w) and len(w) > 1]
    if not safe:
        safe = [w for w in re.findall(r"[\u4e00-\u9fffA-Za-z0-9]+", question) if len(w) > 1]
    return " | ".join(dict.fromkeys(safe))  # 去重


def retrieve(session: Session, question: str, enabled: bool, mode: str) -> list[dict]:
    """关闭开关后不读取任何文档；仅返回 top_k 段，附来源文档名。"""
    if not enabled:
        return []
    expression = build_query_expression(question)
    if not expression:
        return []
    snippets = chunk_repo.search(session, expression, mode, RETRIEVAL_TOP_K)
    log.info("retrieval hits=%d mode=%s", len(snippets), mode)
    return snippets
