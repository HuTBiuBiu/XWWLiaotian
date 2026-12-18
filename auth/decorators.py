"""统一权限守卫入口：页面只导入本模块，不手写鉴权逻辑。"""
from __future__ import annotations

from .provider import require_admin, require_user

__all__ = ["require_user", "require_admin"]
