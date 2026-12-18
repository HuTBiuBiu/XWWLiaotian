"""资料库页：学生只读检索，管理员在管理后台维护；检索开关为个人级。"""
from __future__ import annotations

import streamlit as st

from auth.provider import require_user
from auth.session import current_role
from core.ui import db_session, fail, get_config
from db.repositories import config_repo
from services import library_service


@require_user
def main() -> None:
    st.title("资料库")
    with db_session() as db:
        docs = library_service.list_documents(db)
        cfg = get_config(db)
        enabled = cfg.retrieval_enabled
        mode = cfg.retrieval_mode

    st.caption(f"共 {len(docs)} 份课程资料（由管理员统一维护）。检索不保证覆盖全部资料。")
    if not docs:
        st.info("资料库暂无文档。")

    for doc in docs:
        with st.expander(f"{doc.filename} · {doc.status} · {doc.chunk_count} 段", expanded=False):
            if doc.status == "parse_failed":
                st.warning(f"解析失败：{doc.fail_reason or '未知原因'}。该文档未进入检索。")

    st.subheader("我的检索设置")
    new_enabled = st.checkbox("启用资料检索（关闭后对话只参考学情画像，不读取文档）",
                              value=enabled, key="cfg_retrieval_enabled")
    new_mode = st.selectbox("检索模式", ["keyword", "semantic", "hybrid"],
                            index=["keyword", "semantic", "hybrid"].index(mode)
                            if mode in ("keyword", "semantic", "hybrid") else 0,
                            key="cfg_retrieval_mode")
    if st.button("保存检索设置", key="cfg_retrieval_save_btn"):
        with db_session() as db:
            cfg = get_config(db)
            config_repo.update(db, cfg, retrieval_enabled=new_enabled, retrieval_mode=new_mode)
        st.success("设置已保存。")

    st.subheader("检索测试")
    query = st.text_input("输入问题查看会召回哪些片段", key="retrieval_q")
    if st.button("执行检索", key="retrieval_test_btn"):
        if not query.strip():
            st.warning("请输入问题。")
        else:
            with db_session() as db:
                cfg = get_config(db)
                snippets = library_service.retrieve_for_chat(db, query, cfg)
            if not snippets:
                st.info("没有召回片段（检索已关闭，或无匹配内容）。")
            for i, item in enumerate(snippets, 1):
                st.markdown(f"**[{i}] 来源：{item['filename']} {item.get('loc', '')}**")
                st.caption(item["content"][:500])
    st.caption("当前登录角色：" + current_role() + "；资料上传与删除请在管理后台操作。")


try:
    main()
except Exception as exc:
    fail(exc)
