"""DOCX 解析：段落与表格文本。"""
from __future__ import annotations

from io import BytesIO

from core.errors import ParseError

from .base import BaseParser


class DocxParser(BaseParser):
    def extract(self, data: bytes, filename: str = "") -> list[tuple[str, str]]:
        try:
            from docx import Document

            doc = Document(BytesIO(data))
            blocks = []
            for i, paragraph in enumerate(doc.paragraphs, 1):
                text = paragraph.text.strip()
                if text:
                    blocks.append((text, f"段落{i}"))
            for i, table in enumerate(doc.tables, 1):
                rows = [" | ".join(cell.text.strip() for cell in row.cells) for row in table.rows]
                text = "\n".join(row for row in rows if row.strip(" |"))
                if text:
                    blocks.append((text, f"表格{i}"))
            if not blocks:
                raise ParseError("DOCX 中没有可提取的文字内容。")
            return blocks
        except ParseError:
            raise
        except Exception:
            raise ParseError("DOCX 解析失败，文件可能已损坏。")
