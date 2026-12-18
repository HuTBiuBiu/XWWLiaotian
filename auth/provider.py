"""登录/引导与统一权限守卫。"""
from __future__ import annotations

import streamlit as st

from config.settings import BOOTSTRAP_ADMIN_PASSWORD_HASH, BOOTSTRAP_ADMIN_USERNAME
from core.errors import AuthError, ForbiddenError
from core.logging import log
from db.repositories import audit_repo, user_repo
from db.rls import session_for, system_session

from . import password as pwd
from . import rate_limit
from . import session as sess


def ensure_bootstrap_admin() -> None:
    """首次部署创建管理员；密码只接受哈希，不写明文。"""
    if not BOOTSTRAP_ADMIN_USERNAME or not BOOTSTRAP_ADMIN_PASSWORD_HASH:
        return
    try:
        with system_session() as db:
            if user_repo.get_by_username(db, BOOTSTRAP_ADMIN_USERNAME) is None:
                user_repo.create(db, BOOTSTRAP_ADMIN_USERNAME, BOOTSTRAP_ADMIN_PASSWORD_HASH, "admin")
                audit_repo.write(db, "bootstrap_admin", detail={"username": BOOTSTRAP_ADMIN_USERNAME})
                log.info("bootstrap admin created")
    except Exception as exc:
        log.warning("bootstrap admin skip: %s %s", type(exc).__name__, str(exc)[:200])


def login(username: str, password: str) -> bool:
    username = (username or "").strip()
    rate_limit.check_login(username)
    with system_session() as db:
        user = user_repo.get_by_username(db, username)
        ok = bool(user and user.active and pwd.verify_password(password, user.password_hash))
        rate_limit.record_login(username, ok)
        if ok and user is not None:
            audit_repo.write(db, "login_success", target_user_id=user.id)
            sess.set_login(user.id, user.role, user.auth_version)
            log.info("login success role=%s", user.role)
            return True
        audit_repo.write(db, "login_fail", detail={"username": username[:64]})
        return False


def logout() -> None:
    uid = sess.current_uid()
    if uid:
        try:
            with session_for(uid, sess.current_role()) as db:
                audit_repo.write(db, "logout", actor_id=uid)
        except Exception:
            pass
    sess.clear_login()


def gate() -> bool:
    """未登录只显示登录界面，不渲染导航与任何业务数据。"""
    sess.init_state()
    if sess.validate_session():
        return True
    _render_login()
    return False


def _render_login() -> None:
    st.markdown("## 登录")
    st.caption("学生学情角色对话工具 · 请使用管理员分配的账号登录")
    with st.form("login_form", clear_on_submit=False):
        username = st.text_input("用户名", key="login_username")
        password = st.text_input("密码", type="password", key="login_password")
        submitted = st.form_submit_button("登录", key="login_submit_btn")
    if submitted:
        if login(username, password):
            st.rerun()
        else:
            st.error("用户名或密码错误，或账号已停用。")


def require_user(func):
    """页面级守卫装饰器：避免每个页面手写鉴权。"""
    from functools import wraps

    @wraps(func)
    def wrapper(*args, **kwargs):
        if not sess.validate_session():
            raise AuthError()
        return func(*args, **kwargs)

    return wrapper


def require_admin(func):
    from functools import wraps

    @wraps(func)
    def wrapper(*args, **kwargs):
        if not sess.validate_session():
            raise AuthError()
        if sess.current_role() != "admin":
            raise ForbiddenError()
        return func(*args, **kwargs)

    return wrapper
