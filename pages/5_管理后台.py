"""管理后台：账号管理、共享资料维护、用量与审计（仅 admin）。"""
from __future__ import annotations

import streamlit as st

from auth.password import hash_password, password_errors
from auth.provider import require_admin
from auth.session import current_uid
from core.ui import db_session, fail
from db.repositories import audit_repo, document_repo, user_repo
from services import library_service


@require_admin
def main() -> None:
    st.title("管理后台")
    st.caption("仅管理员可见。学员档案与聊天内容不在本页展示。")

    with db_session() as db:
        users = user_repo.list_all(db)
        docs = library_service.list_documents(db)

    st.subheader("账号管理")
    for user in users:
        with st.expander(f"{user.username} · {user.role} · {'启用' if user.active else '已停用'}"):
            if user.active and st.button("停用账号", key=f"user_deactivate_{user.id}"):
                if st.checkbox("确认停用", key=f"user_confirm_{user.id}"):
                    with db_session() as db:
                        user_repo.set_active(db, user.id, False)
                        audit_repo.write(db, "user_deactivated", current_uid(), user.id)
                    st.rerun()

    with st.expander("新建账号"):
        username = st.text_input("用户名", key="admin_new_username")
        password = st.text_input("初始密码", type="password", key="admin_new_password")
        role = st.selectbox("角色", ["student", "admin"], key="admin_new_role")
        if st.button("创建账号", key="admin_create_user_btn"):
            errors = password_errors(password)
            if errors:
                st.error("密码不符合策略：" + "、".join(errors))
            elif not username.strip():
                st.error("请输入用户名。")
            else:
                try:
                    with db_session() as db:
                        if user_repo.get_by_username(db, username.strip()):
                            st.error("用户名已存在。")
                        else:
                            user_repo.create(db, username.strip(), hash_password(password), role)
                            audit_repo.write(db, "user_created", current_uid(), detail={"username": username.strip()})
                            st.success("账号已创建。")
                            st.rerun()
                except Exception:
                    st.error("创建失败，请稍后重试。")

    st.subheader("共享课程资料")
    uploaded = st.file_uploader("上传 pdf / docx / txt（单文件 ≤20MB）",
                                type=["pdf", "docx", "txt"], key="admin_doc_uploader")
    if st.button("上传资料", key="admin_doc_upload_btn"):
        if uploaded is None:
            st.warning("请先选择文件。")
        else:
            try:
                with db_session() as db:
                    doc = library_service.upload_document(
                        db, current_uid(), uploaded.name, uploaded.getvalue()
                    )
                    audit_repo.write(db, "document_uploaded", current_uid(),
                                     detail={"filename": uploaded.name[:200]})
                if doc.status == "parse_failed":
                    st.warning(f"已保存记录，但解析失败：{doc.fail_reason}")
                else:
                    st.success(f"上传成功，生成 {doc.chunk_count} 个检索片段。")
                st.rerun()
            except Exception as exc:
                st.error(getattr(exc, "friendly", "上传失败，请稍后重试。"))

    for doc in docs:
        with st.expander(f"{doc.filename} · {doc.status} · {doc.chunk_count} 段"):
            if doc.status == "parse_failed":
                st.warning(doc.fail_reason)
            if st.button("重建索引", key=f"admin_reindex_{doc.id}"):
                with db_session() as db:
                    target = document_repo.get(db, doc.id)
                    count = library_service.reindex_document(db, target)
                    audit_repo.write(db, "document_reindexed", current_uid(),
                                     detail={"filename": doc.filename[:200]})
                st.success(f"已重建 {count} 个片段的索引。")
            if st.checkbox("确认删除", key=f"admin_doc_confirm_{doc.id}"):
                if st.button("删除资料", key=f"admin_doc_delete_{doc.id}"):
                    with db_session() as db:
                        target = document_repo.get(db, doc.id)
                        library_service.delete_document(db, target)
                        audit_repo.write(db, "document_deleted", current_uid(),
                                         detail={"filename": doc.filename[:200]})
                    st.rerun()

    st.subheader("审计日志")
    with db_session() as db:
        logs = audit_repo.list_recent(db, 50)
    for item in logs:
        st.caption(f"{item.created_at} · {item.action} · actor={item.actor_id or '-'}")
    st.caption(f"当前登录账号：{current_uid()}")


try:
    main()
except Exception as exc:
    fail(exc)
