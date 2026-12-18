"""资料库服务：admin 写入 / 学生只读；解析异常按单文档隔离。"""
from __future__ import annotations

import hashlib
import uuid

from sqlalchemy import text
from sqlalchemy.orm import Session

from core.errors import ParseError, ValidationError
from core.logging import log
from db.models import Document, UserConfig
from db.repositories import chunk_repo, document_repo, usage_repo
from parsers.docx_parser import DocxParser
from parsers.pdf_parser import PdfParser
from parsers.splitter import split_text
from parsers.txt_parser import TxtParser
from retrieval import retriever

MAX_FILE_BYTES = 20 * 1024 * 1024
_PARSERS = {".pdf": PdfParser(), ".docx": DocxParser(), ".txt": TxtParser()}


def list_documents(db: Session) -> list[Document]:
    return document_repo.list_all(db)


def upload_document(db: Session, admin_id: uuid.UUID, filename: str, data: bytes) -> Document:
    usage_repo.check_upload_quota(db, admin_id)
    if not data:
        raise ValidationError("文件为空，请重新选择。")
    if len(data) > MAX_FILE_BYTES:
        raise ValidationError("文件超过 20MB 上限，请压缩后上传。")
    suffix = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    parser = _PARSERS.get(suffix)
    if parser is None:
        raise ValidationError("仅支持 pdf、docx、txt 格式。")

    file_hash = hashlib.sha256(data).hexdigest()
    doc = document_repo.create(db, filename[:255], file_hash, admin_id)
    try:
        blocks = parser.extract(data, filename)
        chunks = split_text(blocks)
        if not chunks:
            raise ParseError("文档内容为空，未生成可检索片段。")
        chunk_repo.insert_many(db, doc.id, chunks)
        doc.chunk_count = len(chunks)
        doc.status = "ready"
        log.info("document parsed chunks=%d", len(chunks))
    except ParseError as exc:
        # 只标记本文档失败，不阻断整体流程
        document_repo.mark_failed(db, doc, exc.detail or exc.friendly)
    except Exception as exc:
        document_repo.mark_failed(db, doc, type(exc).__name__)
    usage_repo.record_upload(db, admin_id)
    return doc


def reindex_document(db: Session, doc: Document) -> int:
    """按现有分片内容重建分词与 FTS 索引，不需重新上传文件。"""
    from parsers.splitter import tokenize

    rows = db.execute(
        text("SELECT id, content FROM chunks WHERE document_id = :d"), {"d": str(doc.id)}
    ).mappings().all()
    for row in rows:
        tokens = tokenize(row["content"])
        db.execute(
            text("UPDATE chunks SET tokens = :t, search_vector = to_tsvector('simple', :t) WHERE id = :i"),
            {"t": tokens, "i": str(row["id"])},
        )
    return len(rows)


def delete_document(db: Session, doc: Document) -> None:
    chunk_repo.delete_for_document(db, doc.id)
    document_repo.delete(db, doc)


def retrieve_for_chat(db: Session, question: str, cfg: UserConfig) -> list[dict]:
    return retriever.retrieve(db, question, cfg.retrieval_enabled, cfg.retrieval_mode)
