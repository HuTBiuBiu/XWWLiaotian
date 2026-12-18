"""导入检查：全部核心模块可加载（页面脚本需 Streamlit 运行环境，不在单测导入）。"""
from __future__ import annotations

import importlib

MODULES = [
    "config.settings", "config.api_schemas", "config.llm_schemas", "config.db_schemas",
    "core.errors", "core.logging", "core.ui",
    "auth.password", "auth.provider", "auth.rate_limit", "auth.session", "auth.decorators",
    "db.base", "db.engine", "db.models", "db.rls",
    "db.repositories.user_repo", "db.repositories.profile_repo", "db.repositories.document_repo",
    "db.repositories.chunk_repo", "db.repositories.session_repo", "db.repositories.config_repo",
    "db.repositories.usage_repo", "db.repositories.audit_repo",
    "parsers.pdf_parser", "parsers.docx_parser", "parsers.txt_parser", "parsers.splitter",
    "retrieval.retriever", "llm.base", "llm.factory", "llm.openai_compat", "llm.ollama",
    "llm.prompts", "llm.stream_utils",
    "services.profile_service", "services.library_service", "services.chat_service",
    "services.export_service",
]


def test_all_modules_importable():
    for name in MODULES:
        importlib.import_module(name)
