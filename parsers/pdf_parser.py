"""PDF 解析：pypdf 主，pdfplumber 兜底；加密/扫描件单独报错。"""
from __future__ import annotations

from io import BytesIO

from core.errors import ParseError

from .base import BaseParser


class PdfParser(BaseParser):
    def extract(self, data: bytes, filename: str = "") -> list[tuple[str, str]]:
        try:
            from pypdf import PdfReader

            reader = PdfReader(BytesIO(data))
            if reader.is_encrypted:
                raise ParseError("加密 PDF 无法解析，请提供未加密版本。")
            blocks = []
            for index, page in enumerate(reader.pages, 1):
                text = (page.extract_text() or "").strip()
                if text:
                    blocks.append((text, f"第{index}页"))
            if blocks:
                return blocks
        except ParseError:
            raise
        except Exception:
            pass  # 尝试 pdfplumber

        try:
            import pdfplumber

            blocks = []
            with pdfplumber.open(BytesIO(data)) as pdf:
                for index, page in enumerate(pdf.pages, 1):
                    text = (page.extract_text() or "").strip()
                    if text:
                        blocks.append((text, f"第{index}页"))
            if blocks:
                return blocks
        except Exception:
            pass
        raise ParseError("PDF 无可提取文本，可能是扫描件或文件已损坏。")
