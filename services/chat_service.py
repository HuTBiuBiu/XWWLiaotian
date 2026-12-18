"""聊天服务：会话隔离、上下文预算裁剪、流式输出与来源标记。"""
from __future__ import annotations

import uuid
from collections.abc import Callable, Iterator

from sqlalchemy.orm import Session

from config.llm_schemas import LLMParams
from config.settings import CONTEXT_CHAR_BUDGET, HISTORY_ROUNDS
from core.logging import log
from db.models import ChatSession, UserConfig
from db.repositories import session_repo
from llm import prompts
from llm.factory import build_client

from . import library_service, profile_service


def list_sessions(db: Session, user_id: uuid.UUID) -> list[ChatSession]:
    return session_repo.list_for_user(db, user_id)


def get_session(db: Session, user_id: uuid.UUID, session_id: uuid.UUID) -> ChatSession:
    obj = session_repo.get(db, user_id, session_id)
    if obj is None:
        from core.errors import NotFoundError
        raise NotFoundError()
    return obj


def create_session(db: Session, user_id: uuid.UUID, profile_id: uuid.UUID | None = None) -> ChatSession:
    return session_repo.create(db, user_id, "新会话", profile_id)


def delete_session(db: Session, obj: ChatSession) -> None:
    session_repo.delete(db, obj)


def trim_history(history: list[dict], budget: int = CONTEXT_CHAR_BUDGET,
                 rounds: int = HISTORY_ROUNDS) -> list[dict]:
    """历史裁剪：轮数上限 + 字符预算，保留最近对话。"""
    kept = history[-(rounds * 2):]
    while kept and sum(len(h["content"]) for h in kept) > budget:
        kept.pop(0)
    return kept


def build_messages(db: Session, user_id: uuid.UUID, session_obj: ChatSession,
                   question: str, cfg: UserConfig) -> tuple[list[dict], list[dict]]:
    """返回 [(role,content)] 与本次召回片段；来源由页面展示。"""
    profile_summary = ""
    if session_obj.profile_id:
        profile = profile_service.get_profile(db, user_id, session_obj.profile_id)
        profile_summary = profile_service.profile_summary(profile)

    snippets = library_service.retrieve_for_chat(db, question, cfg)

    history_rows = session_repo.list_messages(db, session_obj.id)
    history = trim_history([{"role": m.role, "content": m.content} for m in history_rows])

    prompt = prompts.build_chat_prompt(profile_summary, snippets, history, question)
    messages = [{"role": "system", "content": prompts.SYSTEM_PROMPT},
                {"role": "user", "content": prompt}]
    return messages, snippets


def stream_answer(
    db: Session,
    user_id: uuid.UUID,
    session_id: uuid.UUID,
    question: str,
    cfg: UserConfig,
    credential: str,
    cancelled: Callable[[], bool],
) -> Iterator[str]:
    """流式产出文本；长请求期间不持有写事务，结束后由调用方另开事务落库。"""
    obj = get_session(db, user_id, session_id)
    messages, _ = build_messages(db, user_id, obj, question, cfg)
    client = build_client(cfg.backend, cfg.base_url, cfg.model, credential)
    try:
        for chunk in client.stream_chat(
            messages,
            LLMParams(temperature=cfg.temperature, top_p=cfg.top_p, max_tokens=cfg.max_tokens),
            cancelled,
        ):
            if chunk.finish_reason == "cancelled":
                log.info("stream cancelled by user")
                return
            if chunk.delta:
                yield chunk.delta
    except Exception as exc:
        from core.errors import friendly_message
        log.warning("stream failed type=%s", type(exc).__name__)
        yield "\n\n[回答失败：" + friendly_message(exc) + "]"
