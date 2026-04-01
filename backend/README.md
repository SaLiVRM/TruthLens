# TruthLens 后端（第一步：NewsAPI → SQL Server）

## 你需要

- Python 3.11+
- Docker Desktop（推荐）或本机已安装的 SQL Server 2022
- NewsAPI Developer 的 `NEWS_API_KEY`

## 1. 起 SQL Server

在 `backend` 目录：

```powershell
docker compose up -d
```

数据库库名默认是 `truthlens`。连接方式有两种：

1. **SQL 身份验证**（用户名/密码）：使用 `.env.example` 中的 `sa` 模式（如果你有密码）。
2. **Windows 身份验证（推荐）**：使用 `.env` 里的 `Trusted_Connection=yes`（不需要 SQL 用户名密码）。

如果你只支持 **Windows 身份验证**（没有 SQL 用户名密码），请确保 `.env` 里的 `DATABASE_URL` 使用的是：

- `Trusted_Connection=yes`
- `ODBC Driver 17 for SQL Server`（或你机器的驱动名）

并把 `SERVER` 改成你在 SSMS 连接时看到的服务器名（例如 `localhost` 或 `localhost\SQLEXPRESS`）。

## 2. 配置环境变量

```powershell
copy .env.example .env
```

用编辑器打开 `.env`，把 `NEWS_API_KEY=` 改成你在 newsapi.org 账户里的 Key。

## 3. 一键启动 API（推荐照抄）

### 第一次运行（确保依赖已装）
```powershell
cd "C:\Users\29431\Desktop\2026应用\TruthLens\backend"
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
```

### 每次重启后端（只要跑这一句）
```powershell
cd "C:\Users\29431\Desktop\2026应用\TruthLens\backend"
.\.venv\Scripts\python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8089
```

首次启动会自动建表 `articles`。

## 4. 第一次拉新闻（会消耗 1 次 NewsAPI 请求）

浏览器打开 Swagger：**http://127.0.0.1:8089/docs**

- 展开 `POST /api/ingest/newsapi` → Try it out → 可改 `q` 为 `China` → Execute

或 PowerShell：

```powershell
Invoke-RestMethod -Method Post "http://127.0.0.1:8089/api/ingest/newsapi?q=China&page_size=20"
```

## 5. 查看列表

- **GET** http://127.0.0.1:8089/api/articles  
- **GET** http://127.0.0.1:8089/health  

## Developer 档提醒

- 每日请求次数有限，**不要狂点** ingest。
- 若返回 `sourceTooOld` 或类似提示，属于免费档限制，可换关键词或隔日再试。

下一小步（你准备好后）：接入通义千问，对 `article.content` 做抽取，写入 `extractions` 表。
