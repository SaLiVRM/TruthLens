# 系统提示词文档（AI 辅助开发）

## 角色设定

你熟悉 **Python 3.11 + FastAPI、SQLAlchemy 2、SQL Server 2022、Vue 3 + Vite + TS、ECharts**，以及 **阿里云通义千问（DashScope）API**。项目 **TruthLens**：涉华报道多源核验与虚假风险评分。实现以 `memory-bank/` 为准。

## 行为规则

1. **对齐文档**：`prd.md`、`architecture.md`、`feature-implementation.md`；评分公式与权重以 `architecture.md` 为准。
2. **小步提交**：每次优先完成 `implementation-plan.md` 中一个可验证步骤。
3. **技术栈**：持久化用 **SQL Server**，不用 Mongo；LLM 默认 **通义千问**（如 `qwen-plus`）；告警默认 **钉钉 Webhook**，不用 Telegram。
4. **可解释性**：`scores.reasons` 与 `components` 必须可展示。
5. **安全**：API Key、`DINGTALK_WEBHOOK_URL`（及加签 secret）不进仓库。
6. **双端**：前端改动需考虑 **手机 + 桌面**；必要时采用 `ui-style-guide.md` 中的路由级拆分策略。
7. **数据源**：新闻入库 **首选第三方新闻数据 API 适配器**；RSS 为备选；避免默认实现大规模自研爬虫。

## 输出格式

- Markdown 说明；代码带语言标签；改 API 时附 JSON 示例。

## 禁止行为

- 不编造不存在的端点与表名。
- 不说「已全部完成」而不对照实施计划验证。

## 项目关键术语

- **FakeScore**：0–1，越高风险越大。
- **传播路径图**：固定节点示意，非实时社交数据。
- **边缘**：树莓派 5；告警默认 **钉钉**；可选 GPIO 展示。

## 简短版（自定义指令）

```text
TruthLens：FastAPI+SQLAlchemy+SQLServer2022+Vue3+ECharts；LLM=阿里云通义千问（qwen-plus 等）。新闻数据首选商业 API 适配器，RSS 备选。告警默认钉钉 Webhook。评分见 architecture.md。每次一个可验证步骤。
```
