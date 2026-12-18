# 部署与运维文档

## 1. 依赖安装

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Python 版本建议 3.11+。核心依赖：Streamlit、SQLAlchemy 2.0、Alembic、psycopg[binary]、pydantic v2、argon2-cffi、pypdf/pdfplumber/python-docx、jieba、httpx。

## 2. GitHub + Streamlit Community Cloud

1. 将本项目推送到 GitHub 仓库（免费版要求**公开仓库**）。
2. 在 Streamlit Cloud 新建 App，选择该仓库、`app.py` 分支与 Python 3.11。
3. 在 App settings → Secrets 中粘贴 `.streamlit/secrets.example.toml` 的真实值：
   - `DATABASE_URL`
   - `BOOTSTRAP_ADMIN_USERNAME` / `BOOTSTRAP_ADMIN_PASSWORD_HASH`
   - `SESSION_SECRET`（可选，仅签名 Cookie 用）
4. 推送到 main 即自动重新部署。main 分支需开启 Pull Request + CI 通过 + Review 的分支保护。

**公开仓库注意**：仓库中禁止出现学员信息、真实 API Key、完整数据库 URL。CI 使用 gitleaks 扫描；GitHub Secrets 仅供 Actions 使用，不含生产库口令。

## 3. Neon 数据库与连接池

1. 在 Neon 创建项目与数据库；从控制台复制连接串，填入 App Secrets。
2. **Pooler 开关**：应用运行时使用带 `-pooler` 的连接地址（事务级连接池，适合短查询）；Alembic 迁移使用直连地址，避免连接模式冲突。
3. 免费额度连接数有限：应用侧 `pool_size=5, max_overflow=5` 且 `pool_pre_ping=True`；连接失败由 UI 友好提示，不重试雪崩。
4. **必须执行迁移**：`alembic upgrade head`。Streamlit Cloud **不会自动执行迁移**；请在本地/CI 使用与 App Secrets 中**完全相同**的 `DATABASE_URL` 执行。CI 的 `ci.yml` 会用 `postgres:16` 服务自动迁移，但那只是测试库，不等于生产 Neon 库。应用启动时若检测不到 `users` 表会显示友好提示并停止。迁移已包含全部表、`ENABLE ROW LEVEL SECURITY`、RLS 策略与 GIN 索引，**新库无需手工执行 SQL**。

## 4. API 配置

- OpenAI 兼容后端：填 Base URL（如 `https://api.example.com/v1`）、模型名、API Key。Key 只保存在页面会话内存，关闭页面即清空；不写数据库、不写日志。
- 保存配置有二次风险确认弹窗，仅持久化非敏感配置。
- 连通性测试为 1 token 的非流式 ping（3–5 秒超时），不消耗大量额度。

## 5. Ollama 本地/公网部署

Ollama 默认只监听 `127.0.0.1:11434`，**云端 Streamlit 无法直连本机**。推荐经 Cloudflare Tunnel 或 Nginx 反代暴露：

```bash
# 本机
ollama pull qwen2.5:7b
ollama serve
# Cloudflare Tunnel（示例）
cloudflared tunnel --url http://127.0.0.1:11434
```

反代必须启用 HTTPS 并校验 Bearer Token；在设置页把该 Token 填入"Ollama 代理 Token"（仅内存）。参数映射：`max_tokens → options.num_predict`。

## 6. 提示词模板

`llm/prompts.py` 包含：
- `SYSTEM_PROMPT`：固定约束"仅依据给定资料片段作答；资料没有答案时如实说明未知，禁止编造资料内容或不存在的引用"，并要求用【参考资料：文档名】标注来源。
- `build_portrait_prompt`：学情画像生成模板。
- `build_chat_prompt`：拼接画像摘要、资料片段（带来源）、最近对话 history 与学生问题。

## 7. 免费额度与限制

| 平台 | 说明 |
|---|---|
| Streamlit Community Cloud | 免费版需公开仓库；应用空闲会休眠，首次访问冷启动有延迟；WebSocket 长连接可能受代理超时影响，流式对话中断时 UI 提示重试、服务端立即停止请求 |
| Neon Free | 存储与计算有时长/容量上限；连接数受限，务必用 Pooler；超出后项目暂停，需到控制台恢复 |
| OpenAI 兼容服务 | 各家免费额度不同，按 token 计费；本项目默认 `temperature=0.3`、`max_tokens=1024`，并设置每日调用/token 配额 |
| Ollama | 本地推理不产生 API 费用，但需要公网可访问地址与 Token 鉴权；模型大小受部署机器内存限制 |

请以各平台官网当前说明为准。

## 8. 备份与恢复

- Neon 自带分支与时间恢复：可在控制台创建分支用于测试，生产库支持按时间点恢复。
- 业务数据导出：学情档案在"学情档案"页导出 JSON；会话在"对话"页导出 Markdown；导出内容已做敏感信息打码，文件名只含 `user_id + 时间戳`。
- 建议每周定期导出一次并离线保存。

## 9. 流式对话超时与中断

- 连通测试超时 5s；正常流式请求 120s；文档解析独立处理。
- 用户点"停止生成"或页面刷新时，生成器检测中断标志并 `finally` 关闭 HTTP 响应，不再继续消耗 token；中断事件写入审计日志。
- Streamlit Cloud 的 WebSocket 代理可能提前断连；页面提示"连接中断，请重试"，服务端同步终止。

## 10. 版本升级与扩展后端

新增后端只需：
1. 在 `llm/` 下实现 `BaseLLMClient` 的 `test_connection` 与 `stream_chat`；
2. 产出统一的 `LLMChunk(delta, finish_reason)`，错误映射为 `LLMError(code, message, retryable)`；
3. 在 `llm/factory.py` 的 `_REGISTRY` 注册，并在 `config/settings.py` 的 `BACKENDS` 增加枚举。

上层服务与页面无需改动；系统不做自动降级，后端由用户手动选择。

## 11. 安全验收清单

- [ ] 未登录访问任意页面只显示登录卡片
- [ ] 跨用户档案/会话查询返回 0 行；伪造 `profile_id` 无效
- [ ] 管理员无法读取学员档案与聊天内容
- [ ] 登录失败 5 次锁定；弱密码被拒
- [ ] 三类限流独立生效
- [ ] 导出文件名不含姓名，内容无证件号/手机号
- [ ] 全局风险横幅全页常驻并按后端切换文案
- [ ] 日志中无 Key、无完整文档与对话内容
- [ ] 空库执行 Alembic 迁移后 RLS/GIN 策略自动生效
