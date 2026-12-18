"""全局配置：只从环境变量 / Streamlit Secrets 读取，禁止硬编码密钥。"""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"


def _secret(name: str, default: str = "") -> str:
    """优先读 Streamlit Secrets，其次环境变量；未配置返回默认值。"""
    try:
        import streamlit as st

        if name in st.secrets:
            return str(st.secrets[name])
    except Exception:  # 非 Streamlit 环境（测试/CI）忽略
        pass
    return os.environ.get(name, default)


DATABASE_URL = _secret("DATABASE_URL")

# 应用运行角色：Neon 默认 owner 带 BYPASSRLS 会绕过 RLS，需用无该属性的普通角色。
# 该角色由迁移 0003 创建并授权；设为 "none" 可关闭切换（仅调试用）。
APP_ROLE = _secret("APP_ROLE", "app_user")

BOOTSTRAP_ADMIN_USERNAME = _secret("BOOTSTRAP_ADMIN_USERNAME", "admin")
BOOTSTRAP_ADMIN_PASSWORD_HASH = _secret("BOOTSTRAP_ADMIN_PASSWORD_HASH")
SESSION_SECRET = _secret("SESSION_SECRET")

# 超时（秒）：连通测试短、正常流式长、解析独立
TIMEOUT_PING = 5.0
TIMEOUT_STREAM = 120.0
TIMEOUT_PARSE = 90.0

# 参数范围（前后端共用，服务端二次校验）
PARAM_RANGES = {
    "temperature": (0.0, 1.0, 0.3),
    "top_p": (0.1, 1.0, 0.9),
    "max_tokens": (128, 8192, 1024),
}

# 检索与上下文
RETRIEVAL_TOP_K = 4
CHUNK_SIZE = 500
CHUNK_OVERLAP = 50
HISTORY_ROUNDS = 6
CONTEXT_CHAR_BUDGET = 6000
PROFILE_CHAR_BUDGET = 800

# 限流
LOGIN_MAX_FAILS = 5
LOGIN_LOCK_MINUTES = 15
UPLOAD_LIMIT_PER_HOUR = 10
LLM_CALLS_PER_DAY = 200
LLM_TOKENS_PER_DAY = 120_000

# 会话
SESSION_IDLE_MINUTES = 30
SESSION_ABS_HOURS = 12

# 缓存 TTL（秒）
CACHE_TTL = 300

# 后端枚举（新增后端在此扩展 + factory 注册）
BACKENDS = ("openai_compatible", "ollama")
RETRIEVAL_MODES = ("keyword", "semantic", "hybrid")
