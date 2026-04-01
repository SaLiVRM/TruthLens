# TruthLens 全栈启动说明（Windows 本机）

> 本项目包含：`backend`（FastAPI + SQL Server）、`frontend`（Vue3 + Vite + ECharts）、`edge`（树莓派边缘脚本）以及一个用于展示文章分析工作流的可视化页面。
>
> 下面以你当前的 Windows 开发环境为准，给出“推荐的一键启动方式”和“手动分步启动方式”。

---

## 0. 前置条件

- 操作系统：Windows 10+
- 已安装：
  - Python 3.11+（用于 backend）
  - Node.js 20+（用于 frontend）
  - 本机 SQL Server 2022 实例（或通过 Docker 起一个 2022 实例，但当前机器未检测到 docker 命令，推荐直接用本机 SQL Server）

> 提示：`backend/app/config.py` 默认使用 Windows 身份验证与 `ODBC Driver 17 for SQL Server`；如需修改连接字符串，请编辑 `backend/.env` 或 `.env.example` 中的 `DATABASE_URL`。

---

## 1. 准备 SQL Server 数据库

1. 确保本机 SQL Server 实例已启动，并能通过 SSMS 连接，例如：
   - 服务器名：`localhost` 或 `localhost\SQLEXPRESS`
2. 确保本机已安装 `ODBC Driver 17 for SQL Server`（当前环境已经检测到）。  
3. 无需预先创建数据库，后端首次启动时会自动创建名为 `truthlens` 的数据库与所需表（见 `app/database.py::init_db`）。

如果你想使用 Docker 方式，可以在 `backend/` 下执行：
```powershell
docker compose up -d
```
_（前提是系统已安装 Docker Desktop；当前环境未检测到 docker 命令，此步骤可跳过。）_

---

## 2. 配置 backend 环境变量

在 `backend` 目录：

```powershell
cd backend
copy .env.example .env
```

然后用编辑器打开 `backend/.env`：

- 将 `NEWS_API_KEY=` 设置为你在 `newsapi.org` 上申请的 Developer Key（如仅希望使用现有演示数据，也可以暂不调用新的 ingest）。
- 若你的 SQL Server 实例名与默认不一致，可按注释修改 `DATABASE_URL` 中的 `SERVER=` 部分。

> 重要：`.env` 已被 `.gitignore` 忽略，请不要把真实密钥提交到仓库。

---

## 3. 一键启动脚本（推荐）

在项目根目录 `TruthLens` 下已经生成了 `run_all.bat`，它会：

1. 创建或复用 `backend/.venv` 虚拟环境，并安装后端依赖。
2. 在一个新命令窗口中启动后端 API：`uvicorn app.main:app --host 127.0.0.1 --port 8089`。
3. 在另一个新命令窗口中启动前端开发服务器：`npm run dev`（在 `frontend/` 目录）。

使用方式（在根目录）：

```powershell
.\run_all.bat
```

启动完成后：

- 后端 Swagger 文档：`http://127.0.0.1:8089/docs`
- 前端页面：`http://127.0.0.1:5173`（Vite 默认端口）

前端内含页面：

- 首页：文章列表 + 风险分布图。
- 详情页：`/article/:id`，展示抽取的事件结构与 FakeScore 组成。
- 多源对比：`/compare`。
- 传播路径示意：`/propagation`。
- **工作流可视化页**：`/workflow` —— 以节点图展示文章分析工作流结构，并可对某个 `article_id` 运行一次工作流，查看每个节点的状态与耗时（用于给老师/评委展示类似 Dify 的工作流效果）。

---

## 4. 手动分步启动（如需单独调试某一端）

### 4.1 启动 backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8089
```

首次启动会：

- 使用 `DATABASE_URL` 连接 SQL Server；
- 自动创建 `truthlens` 数据库和表；
- 写入少量 `media_trust` 种子数据。

> 自测脚本：在另一个终端中，确保后端已启动后运行：
> ```powershell
> cd backend
> .\.venv\Scripts\python scripts\self_test.py
> ```
> 正常情况下输出 `ALL_OK` 与若干检查项。

### 4.2 启动 frontend

```powershell
cd frontend
npm install
npm run dev
```

浏览器访问：`http://127.0.0.1:5173`。

如需构建生产包：

```powershell
npm run build
```

---

## 5. 工作流可视化与演示路径

- 后端工作流接口：
  - `GET /api/workflow/article-analysis/definition`：返回文章分析工作流结构（节点与边）。
  - `POST /api/workflow/article-analysis/run/{article_id}`：对指定 `article_id` 执行工作流一次，返回每个节点的执行 trace（状态、耗时、输出摘要）。
- 前端路由：`/workflow`
  - 左侧：用 ECharts `graph` 绘制节点图，直观呈现从“数据采集 → LLM/抽取 → 分析 → FakeScore → 边缘告警”的路径。
  - 右侧：展示最近一次对某个 `article_id` 执行工作流时，每个节点的输出与耗时。

这部分可以作为“智能体/工作流”方向的亮点向指导老师和评委展示。

---

## 6. 边缘脚本（可选）

在根目录或 `edge/` 中运行：

```powershell
python edge\sync.py --dry-run --max 2
```

功能：

- 从后端 `GET /api/articles?risk=high_risk` 拉取高风险文章；
- 在非 dry-run 模式下，按缓存与时间间隔控制向钉钉或后端 `/api/edge/alerts` 推送告警；
- dry-run 模式仅在控制台打印，将实际推送留给展台或答辩前配置。

如需在树莓派 5 上长期运行，可配合 `cron` 或 `systemd` 定时执行该脚本。

