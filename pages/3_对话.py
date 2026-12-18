"""对话页：会话隔离、切换档案确认、流式输出、中断与 Markdown 导出。"""
from __future__ import annotations

import uuid

import streamlit as st

from auth.provider import require_user
from auth.session import current_uid
from core.ui import credential, db_session, fail, get_config
from db.repositories import session_repo
from services import chat_service, export_service, profile_service


@st.dialog("切换学情档案")
def _switch_dialog(session_id: uuid.UUID, new_profile_id, has_history: bool) -> None:
    st.write("当前会话已有对话历史。切换档案后，旧历史与新的学情画像可能不匹配。")
    col1, col2, col3 = st.columns(3)
    if col1.button("清空上下文并切换", key="switch_clear_btn"):
        with db_session() as db:
            session_repo.clear_messages(db, session_id)
            obj = chat_service.get_session(db, current_uid(), session_id)
            session_repo.set_profile(db, obj, new_profile_id)
        st.session_state.chat_profile_prev = st.session_state.chat_profile_select
        st.rerun()
    if col2.button("保留历史并切换", key="switch_keep_btn"):
        with db_session() as db:
            obj = chat_service.get_session(db, current_uid(), session_id)
            session_repo.set_profile(db, obj, new_profile_id)
        st.session_state.chat_profile_prev = st.session_state.chat_profile_select
        st.rerun()
    if col3.button("取消", key="switch_cancel_btn"):
        st.session_state.chat_profile_select = st.session_state.chat_profile_prev
        st.rerun()


@require_user
def main() -> None:
    st.title("对话")
    uid = current_uid()
    with db_session() as db:
        sessions = chat_service.list_sessions(db, uid)
        profiles = profile_service.list_profiles(db, uid)

    if not sessions:
        with db_session() as db:
            chat_service.create_session(db, uid)
        st.rerun()

    session_labels = {f"{s.title}（{str(s.id)[:8]}）": s.id for s in sessions}
    chosen = st.selectbox("当前会话", list(session_labels.keys()), key="chat_session_select")
    sid = session_labels[chosen]

    col_new, col_clear, col_delete, col_export = st.columns(4)
    if col_new.button("新建会话", key="chat_new_session_btn"):
        with db_session() as db:
            chat_service.create_session(db, uid)
        st.rerun()
    if col_clear.button("清空对话（保留会话）", key="chat_clear_btn"):
        with db_session() as db:
            session_repo.clear_messages(db, sid)
        st.success("已清空对话记录。")
        st.rerun()
    if col_delete.button("删除会话", key="chat_delete_btn"):
        if st.checkbox("确认删除整条会话", key="chat_delete_confirm"):
            with db_session() as db:
                chat_service.delete_session(db, chat_service.get_session(db, uid, sid))
            st.rerun()
    if col_export.button("导出 Markdown", key="chat_export_btn"):
        with db_session() as db:
            obj = chat_service.get_session(db, uid, sid)
            messages = session_repo.list_messages(db, sid)
        filename, content = export_service.export_session_markdown(uid, obj, messages)
        st.download_button("下载", data=content, file_name=filename,
                           mime="text/markdown", key="chat_download_btn")

    profile_labels = ["（普通答疑，不选档案）"] + [
        f"{p.name}（{str(p.id)[:8]}）" for p in profiles
    ]
    with db_session() as db:
        obj = chat_service.get_session(db, uid, sid)
        current_pid = obj.profile_id
    current_label = next(
        (label for label in profile_labels if current_pid and str(current_pid)[:8] in label),
        profile_labels[0],
    )
    selected_profile = st.selectbox(
        "本次对话使用的学情档案", profile_labels,
        index=profile_labels.index(current_label), key="chat_profile_select",
    )
    new_pid = None
    if selected_profile != profile_labels[0]:
        new_pid = uuid.UUID(selected_profile[selected_profile.rfind("（") + 1:-1])

    with db_session() as db:
        obj = chat_service.get_session(db, uid, sid)
        has_history = bool(session_repo.list_messages(db, sid))
        messages = session_repo.list_messages(db, sid)

    if "chat_profile_prev" not in st.session_state:
        st.session_state.chat_profile_prev = selected_profile
    elif st.session_state.chat_profile_prev != selected_profile:
        if has_history:
            _switch_dialog(sid, new_pid, has_history)
            st.stop()
        with db_session() as db:
            session_repo.set_profile(db, obj, new_pid)
        st.session_state.chat_profile_prev = selected_profile

    for message in messages:
        with st.chat_message(message.role):
            st.markdown(message.content)
            sources = message.sources or []
            if isinstance(sources, list) and sources:
                names = [f"{s.get('filename', '')} {s.get('loc', '')}".strip() for s in sources]
                st.caption("参考资料：" + "、".join(n for n in names if n))

    draft = st.text_area("输入你的问题", height=90, key="chat_draft")
    send = st.button("发送", key="chat_send_btn")
    stop = st.button("停止生成", key="chat_stop_btn")
    if stop:
        st.session_state.chat_stop = True
        st.warning("已请求中断生成。")
    if send and draft.strip():
        st.session_state.chat_stop = False
        holder: dict[str, str] = {"text": ""}

        def generator():
            with db_session() as db:
                cfg = get_config(db)
                for piece in chat_service.stream_answer(
                    db, uid, sid, draft.strip(), cfg, credential(cfg.backend),
                    lambda: bool(st.session_state.chat_stop),
                ):
                    holder["text"] += piece
                    yield piece

        with st.chat_message("assistant"):
            st.write_stream(generator())
        answer = holder["text"].strip()
        if answer and "[回答失败：" not in answer:
            with db_session() as db:
                cfg = get_config(db)
                _, snippets = chat_service.build_messages(
                    db, uid, chat_service.get_session(db, uid, sid), draft.strip(), cfg
                )
                session_repo.append_message(db, uid, sid, "user", draft.strip())
                session_repo.append_message(
                    db, uid, sid, "assistant", answer,
                    sources=[{"filename": s["filename"], "loc": s.get("loc", "")} for s in snippets],
                )
            st.rerun()


try:
    main()
except Exception as exc:
    fail(exc)
