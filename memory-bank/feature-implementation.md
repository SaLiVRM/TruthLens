# 功能实现文档

> 与 `guidance1.0.md` 一致；存储为 **SQL Server**，LLM 为 **通义千问**。  
> **数据采集**：首选 **第三方付费/签约新闻 API**，RSS 为备选（见 `tech-stack.md`）。

---

## F1 数据采集（新闻数据 API 优先）

### 功能描述

从 **外部新闻数据服务** 或 **RSS** 持续获取报道，写入 `articles` 表，按 `url` 去重。你不希望自研大规模爬虫时，**主路径应是供应商 API**：定时拉取、分页游标、WebHook 推送等均以对方文档为准。

### 输入 / 输出

- **输入（API 模式）**：环境变量中的鉴权信息；请求参数如关键词（涉华相关）、语言、时间窗、`page`/`cursor` 等（按供应商）。
- **输入（RSS 备选）**：`config/rss_sources.yaml`；可选 `KEYWORD_FILTER`。
- **输出**：`articles` 新行或更新 `ingested_at`；字段映射统一在适配器内完成（外部字段名 → 内部 `title`/`content`/`source`/`published_at`/`url`）。

### 关键逻辑（推荐结构）

1. 定义抽象接口，例如 `fetch_since(last_sync_time) -> list[NormalizedArticle]`。
2. **CommercialApiProvider**：`httpx` 调对方 REST；处理限流（`Retry-After`、sleep）；解析 JSON 映射到内部模型。
3. **RssProvider**（可选）：`feedparser` + URL 归一化；正文不足再 `BeautifulSoup`。
4. 入库：`INSERT ... ON DUPLICATE KEY UPDATE`；同一 `url` 不重复跑千问（除非 `reanalyze`）。

### 错误处理

- API 超时/5xx：重试与退避；记录 `ingestion_errors`。
- 配额用尽：告警日志 + 钉钉可选通知；降级为仅 RSS（若配置）。

---

## F2 文本处理与通义千问事实抽取

### 功能描述

对正文结构化抽取，输出 JSON 写入 `extractions`。

### 关键逻辑

1. 语言检测；长文可截断（首 4000 + 尾 1500）。
2. 调用 **qwen-plus**（或你在控制台选用的模型），temperature≈0.2，强制 JSON。
3. 同一 `article_id` 覆盖最新一条 `extractions`（MVP）。

### 错误处理

- JSON 损坏：重试一次；失败记 `model_error`。

---

## F3 多源一致性验证

### 功能描述

在 **SQL Server** 内检索相似报道，算 `C`。

### 关键逻辑

1. SQL：`published_at` 窗口 ±7 天 + 解析 `events` JSON 比地点。
2. Jaccard + 实体重叠；`C = min(1, 一致源数/3)`。
3. 无候选：`C=0`，`reasons` 含「缺乏独立来源支持」。

---

## F4 媒体可信度

- 未知来源 `T=0.45`；`source_aliases.yaml` 映射域名到 `source_key`。

---

## F5 语义误导检测

- 千问短调用：标题 vs 正文；输出 `S` 与一句原因。

---

## F6 虚假信息综合评分

- 公式见 `architecture.md`；写 `scores` 表，`reasons`/`components` 用 JSON 列。

---

## F7 树莓派 5 边缘节点

### 功能描述

采集/缓存；高风险时 **钉钉 Webhook** 推送（默认），与通义/阿里云生态一致，接入见 `tech-stack.md`。

### 关键逻辑

1. `systemd timer` 或 `cron` 每 15 分钟跑 `edge/sync.py`。
2. 若边缘侧也拉新闻：**调同一套 API 客户端**（或只从局域网后端同步任务结果），避免在 Pi 上重复实现爬虫。
3. 高风险：`alerts.log` + **`DINGTALK_WEBHOOK_URL` POST**（默认）；可选 SMTP 或 **GPIO 闪灯** 做展台效果。
4. 不使用 Telegram。

---

## F8 可视化

- 筛选：`risk`、`from`、`to`、`q`；地图对齐 `GET /api/stats/map`。
- API 失败：空态 + 重试。

---

## 附：传播路径图（实现小白版）

| 概念 | 含义 |
|------|------|
| **是什么** | 一张 **有向图**：表示「消息可能从哪类节点流向哪类节点」，用于帮助理解舆情扩散，**不要求真实爬取社交网络 API**。 |
| **本项目做到哪一步** | 用 ECharts **写死 3～4 个节点**（如：Wire/通讯社 → 国际媒体 → 聚合平台 → 社交），连上线即可。 |
| **页面上要写什么** | 副标题：**「以下为传播结构示意，非实时数据」**。 |
| **仍不会做怎么办** | 用 **PPT 一页图** 在答辩讲，前端放静态 PNG 也行。 |
