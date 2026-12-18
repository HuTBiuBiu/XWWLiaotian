"""分片仓储与 FTS 检索：参数化查询，结果带来源文档名。"""
from __future__ import annotations

import uuid

from sqlalchemy import text
from sqlalchemy.orm import Session

from core.logging import log


def insert_many(session: Session, document_id: uuid.UUID, chunks: list[dict]) -> None:
    """chunks: [{content, tokens, chunk_index, loc}]，search_vector 由 tokens 生成。"""
    stmt = text(
        "INSERT INTO chunks (id, document_id, chunk_index, content, tokens, search_vector, loc, created_at) "
        "VALUES (:id, :doc, :idx, :content, :tokens, to_tsvector('simple', :tokens), :loc, now())"
    )
    for chunk in chunks:
        session.execute(
            stmt,
            {
                "id": str(uuid.uuid4()),
                "doc": str(document_id),
                "idx": chunk.get("chunk_index", 0),
                "content": chunk["content"],
                "tokens": chunk.get("tokens", ""),
                "loc": chunk.get("loc", ""),
            },
        )


def search(session: Session, query_expression: str, mode: str, top_k: int) -> list[dict]:
    """query_expression 由 retriever 生成并已清洗；只含分词与 | 连接符。"""
    if mode in ("semantic", "hybrid"):
        # pgvector 为可选扩展，未启用时降级为关键词并给出提示，不报错。
        log.warning("语义检索未启用（缺少 pgvector），已回退关键词检索。mode=%s", mode)
    sql = text(
        "SELECT c.content AS content, c.loc AS loc, d.filename AS filename, "
        "ts_rank(c.search_vector, q) AS score "
        "FROM chunks c JOIN documents d ON d.id = c.document_id, "
        "to_tsquery('simple', :q) q "
        "WHERE c.search_vector @@ q AND d.status = 'ready' "
        "ORDER BY score DESC LIMIT :k"
    )
    rows = session.execute(sql, {"q": query_expression, "k": top_k}).mappings().all()
    return [dict(row) for row in rows]


def delete_for_document(session: Session, document_id: uuid.UUID) -> None:
    session.execute(text("DELETE FROM chunks WHERE document_id = :d"), {"d": str(document_id)})
