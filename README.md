# 学生学情角色对话工具

基于 Streamlit 的 Web 辅导工具：登录后选择自己的学情档案，提问时自动拼接**学情画像摘要 + 管理员维护的课程资料片段 + 当前会话历史**，流式输出适配学生水平的回答。

## 功能

- 学情档案：一个账号可维护多份档案，支持增删改查、导出 JSON、可选画像生成（失败容错）。
- 资料库：管理员统一上传 PDF/DOCX/TXT，自动解析分片；学生只读检索，可关闭检索或切换检索模式。
- 多后端：OpenAI 兼容 API / Ollama，手动选择，不自动降级；短 ping 连通测试。
- 会话：新建/切换/删除、上下文隔离；"清空对话"与"删除会话"分离；上下文预算自动裁剪。
- 安全：登录鉴权 + `user_id` 隔离 + Postgres RLS；三类独立限流；密钥仅会话内存；全局外传风险横幅。

## 本地运行

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
alembic upgrade head
streamlit run app.py
```

配置：复制 `.streamlit/secrets.example.toml` 为 `.streamlit/secrets.toml`，填入 `DATABASE_URL` 与 `BOOTSTRAP_ADMIN_PASSWORD_HASH`（用 `python -c "from auth.password import hash_password; print(hash_password('你的密码'))"` 生成）。

> 未配置数据库时登录门可显示，但业务查询会给出友好错误提示。

## 测试

```powershell
pytest -q
ruff check .
```

设置 `DATABASE_URL` 后会自动运行 RLS 越权测试与限流集成测试；未设置则跳过这两项。

## 目录

见 `DEPLOYMENT.md` 与源码注释。主要分层：`config`（配置与 pydantic 三层模型）、`auth`（鉴权）、`db`（模型/RLS/仓储/迁移）、`parsers`（文档解析）、`retrieval`（检索）、`llm`（统一调用层）、`services`（编排）、`pages`（UI）。

## 部署

见 `DEPLOYMENT.md`：GitHub + Streamlit Community Cloud + Neon 完整步骤。
