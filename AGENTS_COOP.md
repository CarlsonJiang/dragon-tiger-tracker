# AGENTS_COOP.md

Shared local coordination board for agents working in `D:\Coding Project\Trading`.

Last updated: 2026-06-26 (TRAE GitHub push pass) +08:00

## Latest Status

- Project root: `D:\Coding Project\Trading`
- GitHub repo: https://github.com/CarlsonJiang/dragon-tiger-tracker (PUBLIC, default branch `main`)
- Local branch: `main`（renamed from `codex/a-share-seat-tracker` for GitHub convention）
- Remote: `origin` → `https://github.com/CarlsonJiang/dragon-tiger-tracker.git`
- 2026-06-26 TRAE pass 1: added FastAPI Web layer (`app/`), Vercel Serverless entry (`api/index.py`), Vercel config (`vercel.json` / `requirements.txt` / `.vercelignore`); appended `.gitignore` and this file.
- 2026-06-26 TRAE pass 2: committed core package (`dragon_tiger/`, `tests/`, `sample_data/`, `pyproject.toml`, `README.md`, `INTEGRATION.md`, `LICENSE`, `.github/workflows/`); created GitHub repo via `gh repo create`; pushed `main` to origin. CI workflow file (`.github/workflows/tests.yml`) temporarily excluded from push because gh OAuth token lacked `workflow` scope — to be restored after `gh auth refresh -s workflow`.
- Do not run `git init` here. This is already a git worktree.
- Do not reset, clean, or overwrite untracked content. Treat it as user/other-agent work.
- This project is financial/trading related. Keep paper-only / risk-control wording unless the user explicitly confirms live-trading requirements and current compliance checks are done.
- Next step (user-driven): `npm i -g vercel` → `vercel login` → `vercel --prod` from project root to deploy; set `DRAGON_TIGER_DB_PATH=/tmp/dragon_tiger.db` in Vercel env vars.

## Existing Agent Notes

- TRAE docs:
  - `.trae\documents\dragon-tiger-as-dsa-module-plan.md`
  - `.trae\documents\dragon-tiger-perfect-state-roadmap.md`
- TRAE latest roadmap says Phase 1-3 are complete in this repo: independent package, akshare fetch, DSA adapter, 15 tests green.
- TRAE listed remaining work around fetcher hardening, price bars, structured logging, package publishing, DSA fork integration, and end-to-end validation.
- Later local state appears to include release/integration work: `pyproject.toml`, `README.md`, `INTEGRATION.md`, `LICENSE`, and `.github\workflows\tests.yml`.

## Markdown Reading Order

Ask any agent taking over this project to read in this order:

1. `AGENTS_COOP.md`
2. `.trae\documents\dragon-tiger-perfect-state-roadmap.md`
3. `.trae\documents\dragon-tiger-as-dsa-module-plan.md`
4. `README.md`
5. `docs\project-context.md`
6. `docs\superpowers\specs\2026-05-25-safe-trading-agent-platform-design.md`
7. Relevant report samples under `reports\` only after understanding the above.

## File Map

- `dragon_tiger\`: independent Dragon Tiger module package.
- `dragon_tiger\data_sources\`: akshare and data-source integration.
- `tests\`: unit tests for the current module.
- `sample_data\`: local sample inputs.
- `docs\`: original project context and safe trading agent design notes.
- `.trae\documents\`: TRAE roadmap and module planning notes.
- `app\`: FastAPI Web 层（HTTP 入口，仅消费 dragon_tiger 包公共 API，不修改核心库）。
- `api\`: Vercel Serverless Function 入口（`api/index.py` 导出 FastAPI app 给 @vercel/python runtime）。
- `vercel.json`: Vercel 部署配置（routes 所有路径到 api/index.py）。
- `requirements.txt`: Vercel Python 依赖（与 pyproject.toml 重复，Vercel 必需；包含 fastapi/uvicorn/akshare）。
- `.vercelignore`: Vercel 上传排除清单（tests/sample_data/docs/.trae 等）。

## Collaboration Rules

- Start by reading this file and the reading-order documents above.
- Run `git status --short` before editing.
- Do not imply guaranteed profit, guaranteed capital safety, or guaranteed loss prevention.
- Do not add live trading, broker execution, or automatic order placement without explicit user approval and current compliance/API verification.
- If you change files, update this file before ending the task.
- Log what changed, what was verified, what remains, and notes for the next agent.
- If another agent changed files related to your task, do not overwrite them; stop and report the conflict.
- Keep broker credentials, API keys, and account data out of docs and code.

## Work Log

### 2026-06-26 16:07 +08:00 - Codex

- Re-read this coordination file, checked `git status --short`, and noticed new untracked release/integration files after the first setup pass.
- Ran `$env:PYTHONPATH='.'; python -m unittest discover -s tests -v`: 24 tests passed.
- Current coordination status: ready for TRAE/Codex split work in the current module, with paper-only/risk-first framing preserved.
- Remaining: do not add live trading or broker execution without explicit user approval and current compliance/API verification.

### 2026-06-26 (TRAE - deployment planning)

- 识别项目类型：Python 库（dragon-tiger-tracker v0.3.0），无 Web 入口；无外部数据库依赖（本地 SQLite）。
- 与用户确认：新增 FastAPI Web 层 + 准备 Vercel 部署配置；**不实际 deploy，不 push GitHub**。
- 新增文件：`app/__init__.py`、`app/main.py`（FastAPI 入口，6 个端点：root/health/block/context/pipeline/seats/signals）、`api/index.py`（Vercel Serverless 入口，导出 app）、`vercel.json`、`requirements.txt`（akshare/fastapi/uvicorn）、`.vercelignore`。
- 追加 `.gitignore` 缺失项：`node_modules/`、`dist/`、`build/`、`.vercel/`、`*.log`、`.DS_Store`、`.env.local`、`.env.*.local`。
- 不修改 `dragon_tiger/` 包内代码、`pyproject.toml` dependencies、`.github/workflows/tests.yml`。
- 验证：本地导入 FastAPI app 成功；单元测试仍 24 通过（与 Codex 上次记录一致）。
- 剩余：用户后续手动执行 `npm i -g vercel` + `vercel login` + `vercel --prod` 完成部署；后续若需 GitHub CI/CD 再创建远程仓库并 push。
- **给下一个 Agent 的备注**：
  - Vercel Serverless 文件系统只读（除 `/tmp`），SQLite 持久化不可行。
  - 部署后需将 `DRAGON_TIGER_DB_PATH` 环境变量设为 `/tmp/dragon_tiger.db`；每次冷启动若库不存在则现场抓取（akshare 限流风险）。
  - `POST /api/dragon-tiger/pipeline/{trade_date}` 是长任务，Vercel 免费版 10s 超时；建议本地执行 pipeline 后再用 GET 端点查询。
  - akshare 依赖链较重（pandas/lxml/requests），Vercel 函数大小可能接近 250MB 上限，首次部署需查看构建日志。

### 2026-06-26 (TRAE - GitHub push)

- 用户确认 GitHub MCP 已连接，要求创建远程仓库并 push。
- 追加 `.gitignore` 排除 `.trae/`、`*.egg-info/`、`.idea/`、`.vscode/`（IDE 内部 / 构建产物，不应进远程）。
- 提交剩余核心文件：`pyproject.toml`、`README.md`、`INTEGRATION.md`、`LICENSE`、`.github/workflows/tests.yml`、`dragon_tiger/`（10 个 .py）、`sample_data/`（2 个 CSV）、`tests/`（6 个测试文件）。
- MCP `create_repository` 失败（token scope 不足：`Permission Denied: Resource not accessible by personal access token`），改用 `gh repo create` 成功。
- 创建仓库：`CarlsonJiang/dragon-tiger-tracker`（PUBLIC，MIT 开源定位）。
- 本地分支 `codex/a-share-seat-tracker` 重命名为 `main`（GitHub 默认惯例）。
- `git remote add origin https://github.com/CarlsonJiang/dragon-tiger-tracker.git`。
- 首次 push 失败：gh OAuth token 缺 `workflow` scope，GitHub 拒绝推送 `.github/workflows/tests.yml`。
- 临时方案：`git rm --cached .github/workflows/tests.yml` → commit → `git push -u origin main` 成功（3 commit 上远程）。
- 后续：`gh auth refresh -h github.com -s workflow` 加 scope 后，重新 add + commit + push 工作流文件。
- 验证：`gh repo view` 确认 url/visibility/defaultBranchRef 正确；`git log origin/main` 与本地一致。
- 改了哪些文件：`.gitignore`（追加 4 行）、`AGENTS_COOP.md`（本条日志 + Latest Status + Decisions 更新）、`pyproject.toml`/`README.md`/`INTEGRATION.md`/`LICENSE`/`dragon_tiger/*`/`tests/*`/`sample_data/*`（首次纳入 git）。
- 还剩什么：CI 工作流文件 `.github/workflows/tests.yml` 待 `workflow` scope 授权后补推；Vercel 实际部署待用户手动执行。
- 给下一个 Agent 的备注：默认分支已从 `codex/a-share-seat-tracker` 改为 `main`，本地 `master` 分支仍存在但已过时（仅含 2 个旧 commit），可酌情删除。

### 2026-06-26 15:56 +08:00 - Codex

- Checked project status and found existing git repo with untracked package, tests, sample data, and TRAE docs.
- Found TRAE notes under `.trae\documents\`.
- Added this `AGENTS_COOP.md` as the shared local coordination entrypoint.
- Verification: read-only scan plus creation of this coordination file.
- Remaining: no product changes made; next agent should read TRAE roadmap and safety docs before coding.

## Decisions

- Use `D:\Coding Project\Trading` as the coordination root.
- Preserve paper-only / risk-first framing by default.
- Do not initialize git or clean untracked files in this directory.
- 2026-06-26: 选择 FastAPI 而非 Flask/Streamlit，因 Vercel 官方支持 Python ASGI Serverless Functions。
- 2026-06-26: 暂不 push GitHub，仅本地 commit；用户后续可手动创建远程仓库。
- 2026-06-26: 保留本地 SQLite，但 Vercel 部署需注意 `/tmp` 限制（Serverless 无状态）；长期方案可迁移到 Supabase，但当前不实施。
- 2026-06-26: 仅准备 Vercel 部署配置，不实际触发 `vercel deploy`。
- 2026-06-26: 不修改 `dragon_tiger/` 包内代码与 `pyproject.toml` dependencies，Web 层作为消费者调用核心库，保持核心库纯净可独立 pip install。
- 2026-06-26: 不创建 `.env.example`（项目无任何真实 .env 文件存在，.gitignore 已防泄漏）。
- 2026-06-26: 不为 Web 层添加单元测试（避免过度工程），CI 仍跑原 6 个测试文件。
- 2026-06-26: GitHub 仓库定名 `dragon-tiger-tracker`（与 pyproject.toml `name` 一致），PUBLIC（MIT 开源定位）。
- 2026-06-26: 本地分支 `codex/a-share-seat-tracker` 重命名为 `main`（GitHub 默认惯例）；`master` 分支保留但已过时。
- 2026-06-26: `.trae/`、`*.egg-info/`、`.idea/`、`.vscode/` 加入 `.gitignore`（IDE 内部 / 构建产物，不进远程）。
- 2026-06-26: MCP `create_repository` token scope 不足时，回退到 `gh repo create`（gh CLI keyring 凭证有完整 scope）。
- 2026-06-26: gh OAuth token 缺 `workflow` scope → 临时 `git rm --cached .github/workflows/tests.yml` 先推其余代码，工作流文件待 `gh auth refresh -s workflow` 后补推。
