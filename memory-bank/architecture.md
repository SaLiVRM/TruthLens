# 架构文档

> 对齐 `guidance1.0.md`；实现以 **SQL Server + 通义千问 + 树莓派 5** 为准（与早期草案不一致时以本文为准）。

## 总体架构

采用 **「云端分析 + 边缘计算 + 可视化展示」**。

```text
第三方新闻数据 API（首选）/ RSS 等（备选）
        │
        ▼
数据采集模块（适配器统一入库）
        │
        ▼
文本处理模块（翻译 / 事实抽取）
        │
        ▼
多源一致性验证模块
        │
        ▼
虚假信息评分模型（FakeScore）
        │
        ▼
树莓派边缘节点（采集/缓存/告警）
        │
        ▼
可视化展示端（浏览器：桌面 + 手机）
```

## 评分公式（实现须一致）

- `T` = 媒体可信度（0–1，越高越可信）
- `C` = 多源一致性（0–1，越高越一致）
- `S` = 语义误导指数（0–1，越高越误导）

```
source_risk  = 1 - T
consistency_risk = 1 - C
FakeScore = α × source_risk + β × consistency_risk + γ × S
```

**默认权重**：α = **0.25**，β = **0.45**，γ = **0.30**。结果裁剪到 `[0, 1]`。

**档位（边界左闭右开）**：`[0, 0.3)` 可信；`[0.3, 0.6)` 存疑；`[0.6, 1.0]` 高风险。  
`bucket`：`trusted` / `suspicious` / `high_risk`。

## 逻辑模块划分

1. **ingestion**：对接 **新闻数据 API**（主）与可选 **RSS**；归一化为内部 `Article` 模型；去重、入库。
2. **nlp_pipeline**：语言检测；通义千问结构化 JSON 抽取。
3. **verification**：库内按实体 + 时间窗（默认 **±7 天**）检索相似报道；计算 `C`。
4. **scoring**：合成 FakeScore、`reasons[]`、`components`。
5. **edge**：树莓派 5：定时拉取、落盘缓存、高风险 **钉钉 Webhook（默认）**，可选邮件/GPIO（见 `tech-stack.md`）。
6. **bff_api**：FastAPI 聚合查询。
7. **frontend**：Vue + ECharts（响应式或双端布局）。

## 项目目录结构

```text
truthlens/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── services/
│   │   ├── models/
│   │   └── main.py
│   ├── alembic/              # 可选：数据库迁移
│   └── requirements.txt
├── edge/
├── frontend/                 # 或 frontend-desktop + frontend-mobile（见 ui-style-guide）
└── memory-bank/
```

## 数据库设计（SQL Server 2022）

SQL Server 使用 Unicode（`NVARCHAR`）。为降低实现成本，抽取与原因用 **NVARCHAR(MAX)** 存 JSON 字符串（必要时在前端/后端再解析）。

### 表 `articles`

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | BIGINT PK AUTO_INCREMENT |  |
| `url` | VARCHAR(2048) | UNIQUE |
| `title` | TEXT |  |
| `content` | LONGTEXT |  |
| `source` | VARCHAR(128) | 与 `media_trust.source_key` 对齐 |
| `published_at` | DATETIME2 | UTC 存储，展示转本地 |
| `lang` | VARCHAR(8) |  |
| `ingested_at` | DATETIME2 |  |
| `raw_meta` | NVARCHAR(MAX) | RSS 附加字段（JSON 字符串） |

索引：`url` UNIQUE；`published_at`；`source`。

### 表 `extractions`

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | BIGINT PK AUTO_INCREMENT |  |
| `article_id` | BIGINT FK → articles(id) | INDEX |
| `events` | NVARCHAR(MAX) | 与 LLM 输出 schema 一致（JSON 字符串） |
| `model` | VARCHAR(64) | 如 `qwen-plus` |
| `created_at` | DATETIME2 |  |

### 表 `scores`

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | BIGINT PK AUTO_INCREMENT |  |
| `article_id` | BIGINT FK | UNIQUE（每文一条最新；重算 UPDATE） |
| `fake_score` | DECIMAL(6,5) | 0–1 |
| `bucket` | VARCHAR(16) | trusted / suspicious / high_risk |
| `reasons` | NVARCHAR(MAX) | 字符串数组（JSON 字符串） |
| `components` | NVARCHAR(MAX) | source_risk / consistency_risk / semantic_hype（JSON 字符串） |
| `updated_at` | DATETIME2 |  |

### 表 `media_trust`

| 字段 | 类型 | 说明 |
|------|------|------|
| `source_key` | VARCHAR(128) | PK |
| `trust_score` | DECIMAL(5,4) | 0–1 |

**无用户表**（演示期不登录）。

## API 设计

### 文章与评分

- `GET /api/articles?page=1&page_size=20&risk=high|suspicious|trusted&from=&to=ISO8601&q=`
- `GET /api/articles/{id}`：详情 + 最新 `scores` + `extractions`
- `POST /api/articles/{id}/reanalyze`：手动重算（建议仅 `localhost` 或 `ALLOW_REANALYZE=true`）

### 地图与聚合

- `GET /api/stats/map`：按国家代码聚合风险计数；地理规则见 `feature-implementation.md`。

### 多源对比

- `GET /api/articles/{id}/related`
- `GET /api/compare?ids=id1,id2,id3`

### 健康

- `GET /health`：返回 `{ "ok": true, "database": true }`

### 边缘

- 推荐 **拉模式**：边缘定时访问局域网 `GET /api/health`（或同步任务接口）；高风险 **POST** `POST /api/edge/alerts` + `X-Edge-Secret`。告警 **默认转发钉钉群机器人**（由后端或边缘脚本 `requests.post` Webhook），**不依赖 Telegram**。

## 模块依赖关系

- `verification` 依赖 `extractions` 与 `articles`。
- `scoring` 依赖 `verification` 与 `media_trust`。
- `frontend` 只调 FastAPI，不直连 SQL Server。
