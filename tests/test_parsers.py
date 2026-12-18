"""解析边界：空文件、超大文本、TXT 编码与分词。"""
from __future__ import annotations

import pytest

from core.errors import ParseError
from parsers.splitter import split_text, tokenize
from parsers.txt_parser import TxtParser


def test_empty_txt_rejected():
    with pytest.raises(ParseError):
        TxtParser().extract(b"", "empty.txt")


def test_txt_utf8_and_gb18030():
    assert TxtParser().extract("你好".encode("utf-8"), "a.txt")[0][0] == "你好"
    assert TxtParser().extract("你好".encode("gb18030"), "b.txt")[0][0] == "你好"


def test_split_overlap_and_loc():
    blocks = [("x" * 1200, "第1页")]
    chunks = split_text(blocks)
    assert len(chunks) > 1
    assert all(c["loc"] == "第1页" for c in chunks)
    assert all(c["content"].strip() for c in chunks)


def test_tokenize():
    tokens = tokenize("函数单调性与导数应用")
    assert tokens and " " in tokens
