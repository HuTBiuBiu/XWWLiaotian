"""导出服务：文件名仅 user_id + 时间戳；内容敏感模式扫描打码。"""
from __future__ import annotations

import json
import re
import uuid
from datetime import datetime, timezone

from db.models import ChatSession, Message, Profile

_PHONE = re.compile(r"1[3-9]\d{9}")
_ID_CARD = re.compile(r"\d{17}[\dXx]")


def _filename(user_id, suffix: str) -> str:
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    return f"{str(user_id)}_{ts}.{suffix}"


def sanitize(text: str) -> str:
    text = _PHONE.sub("[手机号已隐去]", text or "")
    return _ID_CARD.sub("[证件号已隐去]", text)


def export_session_markdown(user_id, obj: ChatSession, messages: list[Message]) -> tuple[str, str]:
    lines = [
        f"# 会话：{sanitize(obj.title)}",
        f"- 导出时间：{datetime.now(timezone.utc).isoformat()}",
        "",
    ]
    for msg in messages:
        lines.append(f"## {msg.role}")
        lines.append(sanitize(msg.content))
        sources = msg.sources or {}
        if isinstance(sources, list) and sources:
            names = [f"{s.get('filename', '')} {s.get('loc', '')}".strip() for s in sources]
            lines.append("\n> 参考资料：" + "、".join(n for n in names if n))
        lines.append("")
    return _filename(user_id, "md"), "\n".join(lines)


def export_profile_json(user_id: uuid.UUID, profile: Profile) -> tuple[str, str]:
    data = {
        "name": sanitize(profile.name),
        "grade": sanitize(profile.grade),
        "subject": sanitize(profile.subject),
        "level": sanitize(profile.level),
        "weaknesses": sanitize(profile.weaknesses),
        "goals": sanitize(profile.goals),
        "preferences": sanitize(profile.preferences),
        "portrait": sanitize(profile.portrait_text),
    }
    return _filename(user_id, "json"), json.dumps(data, ensure_ascii=False, indent=2)
