"""学情档案页：一个账号下多档案 CRUD / 画像 / 导出。"""
from __future__ import annotations

import uuid

import streamlit as st
from pydantic import ValidationError as PydanticValidationError

from auth.provider import require_user
from auth.session import current_uid
from config.api_schemas import ProfileInput
from core.errors import ValidationError
from core.ui import credential, db_session, fail, get_config
from services import export_service, profile_service


def _fields(prefix: str, profile=None) -> dict:
    get = (lambda key, default: getattr(profile, key, default) or default) if profile else (lambda key, default: default)
    return {
        "name": st.text_input("姓名 *", value=get("name", ""), key=f"{prefix}_name"),
        "grade": st.text_input("年级", value=get("grade", ""), key=f"{prefix}_grade"),
        "subject": st.text_input("学科", value=get("subject", ""), key=f"{prefix}_subject"),
        "level": st.text_input("学习水平", value=get("level", ""), key=f"{prefix}_level"),
        "weaknesses": st.text_area("薄弱点", value=get("weaknesses", ""), key=f"{prefix}_weaknesses"),
        "goals": st.text_area("学习目标", value=get("goals", ""), key=f"{prefix}_goals"),
        "preferences": st.text_area("学习偏好", value=get("preferences", ""), key=f"{prefix}_preferences"),
    }


@require_user
def main() -> None:
    st.title("学情档案")
    st.caption("一个账号可以维护多份档案；档案用于对话时的学情画像参考，也可以不选择直接答疑。")

    with db_session() as db:
        profiles = profile_service.list_profiles(db, current_uid())
        labels = [f"{p.name}（{str(p.id)[:8]}）" for p in profiles]
        selected = st.selectbox("选择档案", ["（不选择）"] + labels, key="profile_select")
        profile = None
        if selected != "（不选择）":
            pid = uuid.UUID(selected[selected.rfind("（") + 1:-1])
            profile = profile_service.get_profile(db, current_uid(), pid)

    with st.expander("新建档案", expanded=not profiles):
        with st.form("profile_new_form"):
            data = _fields("new")
            if st.form_submit_button("保存新档案", key="profile_save_new_btn"):
                try:
                    payload = ProfileInput(**data).model_dump()
                    with db_session() as db:
                        profile_service.save_profile(db, current_uid(), payload)
                    st.success("档案已保存。")
                    st.rerun()
                except (ValidationError, PydanticValidationError) as exc:
                    st.error(getattr(exc, "friendly", "输入内容不符合要求，请检查后重试。"))

    if profile is not None:
        st.subheader("编辑档案")
        with st.form("profile_edit_form"):
            data = _fields(f"edit_{profile.id}", profile)
            if st.form_submit_button("保存修改", key="profile_save_edit_btn"):
                try:
                    payload = ProfileInput(**data).model_dump()
                    with db_session() as db:
                        profile_service.save_profile(db, current_uid(), payload, profile.id)
                    st.success("修改已保存。")
                    st.rerun()
                except (ValidationError, PydanticValidationError) as exc:
                    st.error(getattr(exc, "friendly", "输入内容不符合要求，请检查后重试。"))

        st.markdown("#### 学情画像（可选）")
        st.caption(profile.portrait_text or "尚未生成画像。画像生成失败不会影响档案保存。")
        if st.button("生成 / 重新生成画像", key="portrait_gen_btn"):
            with st.spinner("正在生成画像…"):
                with db_session() as db:
                    cfg = get_config(db)
                    ok, message = profile_service.generate_portrait(
                        db, profile_service.get_profile(db, current_uid(), profile.id),
                        cfg, credential(cfg.backend),
                    )
            (st.success if ok else st.warning)(message)
            if ok:
                st.rerun()

        col_export, col_delete = st.columns(2)
        with col_export:
            if st.button("导出档案 JSON", key=f"profile_export_{profile.id}"):
                filename, content = export_service.export_profile_json(current_uid(), profile)
                st.download_button("下载", data=content, file_name=filename,
                                   mime="application/json", key=f"profile_download_{profile.id}")
        with col_delete:
            if st.checkbox("确认删除此档案", key=f"profile_del_confirm_{profile.id}"):
                if st.button("删除档案", key=f"profile_delete_{profile.id}"):
                    with db_session() as db:
                        profile_service.delete_profile(db, current_uid(), profile.id)
                    st.success("档案已删除。")
                    st.rerun()


try:
    main()
except Exception as exc:
    fail(exc)
