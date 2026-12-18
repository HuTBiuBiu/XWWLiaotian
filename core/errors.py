"""统一异常封装：后端差异与外部错误映射为标准提示。"""
from __future__ import annotations


class AppError(Exception):
    """所有业务异常基类。"""

    code = "app_error"
    friendly = "操作未完成，请稍后重试。"

    def __init__(self, detail: str = "", *, friendly: str | None = None):
        self.detail = detail
        if friendly:
            self.friendly = friendly
        super().__init__(detail or self.friendly)


class AuthError(AppError):
    code = "auth_error"
    friendly = "请先登录后再操作。"


class ForbiddenError(AppError):
    code = "forbidden"
    friendly = "没有权限执行此操作。"


class NotFoundError(AppError):
    code = "not_found"
    friendly = "找不到对应的数据。"


class ValidationError(AppError):
    code = "validation"
    friendly = "输入内容不符合要求，请检查后重试。"


class RateLimitError(AppError):
    code = "rate_limit"
    friendly = "操作过于频繁，请稍后再试。"


class ParseError(AppError):
    code = "parse_error"
    friendly = "文档内容解析失败，可能是文件损坏或已加密。"


class DatabaseError(AppError):
    code = "database"
    friendly = "数据服务暂时不可用，请稍后重试。"


class LLMError(AppError):
    """统一 LLM 错误；code 由适配器映射。"""

    def __init__(self, code: str, detail: str = "", *, retryable: bool = False):
        self.code = code
        self.retryable = retryable
        self.friendly = LLM_FRIENDLY.get(code, "模型调用失败，请稍后重试。")
        super().__init__(detail, friendly=self.friendly)


LLM_FRIENDLY = {
    "timeout": "模型响应超时，请稍后重试。",
    "auth_401": "模型鉴权失败，请检查 API Key 或代理 Token。",
    "model_not_found": "模型不存在，请检查模型名称。",
    "rate_429": "模型服务限流，请稍后再试。",
    "parse_error": "模型返回格式异常，请重试。",
    "network": "无法连接模型服务，请检查地址与网络。",
    "cancelled": "请求已中断。",
    "config": "后端配置不完整，请在设置页检查。",
}


def friendly_message(exc: Exception) -> str:
    """把任意异常转成可展示的友好文案，不泄露堆栈与隐私。"""
    if isinstance(exc, AppError):
        return exc.friendly
    return "系统出现临时问题，请稍后重试。"
