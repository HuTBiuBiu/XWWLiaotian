"""设置页：后端选择、参数范围、连通测试、密钥仅内存、配置二次确认。"""
from __future__ import annotations

import streamlit as st
from pydantic import ValidationError as PydanticValidationError

from auth.provider import require_user
from config.api_schemas import BackendInput, ParamInput
from config.settings import BACKENDS, PARAM_RANGES
from core.ui import credential, db_session, fail, get_config
from db.repositories import config_repo
from llm.factory import build_client


@st.dialog("保存配置风险确认")
def _confirm_save(payload: dict) -> None:
    st.warning(
        "即将把后端地址、模型名称与模型参数保存到数据库；**密钥不会入库**，仅保留在当前页面会话中，"
        "关闭页面即清空。请确认你已了解配置将被持久化。"
    )
    if st.button("确认保存配置", key="cfg_confirm_save_btn"):
        with db_session() as db:
            config_repo.update(db, get_config(db), **payload)
        st.success("配置已保存。")
        st.rerun()


@require_user
def main() -> None:
    st.title("设置")
    with db_session() as db:
        cfg = get_config(db)
        current = {
            "backend": cfg.backend, "base_url": cfg.base_url, "model": cfg.model,
            "temperature": cfg.temperature, "top_p": cfg.top_p, "max_tokens": cfg.max_tokens,
            "retrieval_enabled": cfg.retrieval_enabled, "retrieval_mode": cfg.retrieval_mode,
        }

    st.subheader("后端与模型")
    backend = st.selectbox("后端", BACKENDS,
                           index=BACKENDS.index(current["backend"]) if current["backend"] in BACKENDS else 0,
                           key="cfg_backend_select")
    base_url = st.text_input("后端地址", value=current["base_url"], key="cfg_base_url")
    model = st.text_input("模型名称", value=current["model"], key="cfg_model")

    if backend == "openai_compatible":
        st.text_input("API Key（仅本次会话内存，不保存）", type="password", key="api_key")
    else:
        st.text_input("Ollama 代理 Token（仅本次会话内存，不保存）", type="password", key="ollama_token")
        st.caption("Ollama 需通过 HTTPS 反向代理并启用 Token 鉴权；直连本机地址在云端不可用。")

    t_lo, t_hi, t_def = PARAM_RANGES["temperature"]
    p_lo, p_hi, p_def = PARAM_RANGES["top_p"]
    m_lo, m_hi, m_def = PARAM_RANGES["max_tokens"]
    st.subheader("模型参数")
    temperature = st.slider("temperature", t_lo, t_hi, float(current["temperature"]), 0.05,
                            key="cfg_temperature")
    top_p = st.slider("top_p", p_lo, p_hi, float(current["top_p"]), 0.05, key="cfg_top_p")
    max_tokens = st.number_input("max_tokens", m_lo, m_hi, int(current["max_tokens"]), 64,
                                 key="cfg_max_tokens")

    if st.button("保存配置", key="cfg_save_btn"):
        try:
            params = ParamInput(temperature=temperature, top_p=top_p, max_tokens=max_tokens).model_dump()
            backend_data = BackendInput(
                backend=backend, base_url=base_url, model=model,
                retrieval_enabled=current["retrieval_enabled"],
                retrieval_mode=current["retrieval_mode"],
            ).model_dump()
            payload = {**backend_data, **params}
            _confirm_save(payload)
        except PydanticValidationError:
            st.error("参数超出允许范围，请检查后重试。")

    if st.button("测试连通性", key="cfg_ping_btn"):
        try:
            client = build_client(backend, base_url, model, credential(backend))
            client.test_connection()
            st.success("连通性测试通过（仅发送 1 token 的 ping 请求）。")
        except Exception as exc:
            st.error(getattr(exc, "friendly", "连通性测试失败，请检查地址、模型与鉴权。"))


try:
    main()
except Exception as exc:
    fail(exc)
