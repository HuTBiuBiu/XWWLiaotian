"""导出脱敏：文件名不含姓名，内容不含证件号/手机号。"""
from __future__ import annotations

from uuid import uuid4

from services.export_service import export_profile_json, export_session_markdown, sanitize


def test_sanitize():
    assert "13800138000" not in sanitize("手机 13800138000")
    assert "110101199001011234" not in sanitize("证件 110101199001011234")


def test_profile_filename_has_no_name():
    uid = uuid4()
    profile = type("P", (), {
        "name": "张三", "grade": "初一", "subject": "数学", "level": "中等",
        "weaknesses": "", "goals": "", "preferences": "", "portrait_text": "",
    })()
    filename, content = export_profile_json(uid, profile)
    assert "张三" not in filename
    assert str(uid) in filename
    assert filename.endswith(".json")


def test_session_filename_and_sources():
    uid = uuid4()
    session = type("S", (), {"title": "张三的会话"})()
    msg = type("M", (), {
        "role": "assistant", "content": "记住 13800138000",
        "sources": [{"filename": "高一数学.pdf", "loc": "第3页"}],
    })()
    filename, content = export_session_markdown(uid, session, [msg])
    assert "张三" not in filename
    assert "13800138000" not in content
    assert "高一数学.pdf" in content
