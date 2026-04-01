# 实施计划

> 四周里程碑来自 `guidance1.0.md`；技术栈为 **SQL Server + 通义千问 + 树莓派 5**。

## 优先级说明

- **P0**：答辩闭环必须有。
- **P1**：加分项；可降级为静态/示意。

---

## 步骤列表

### 1. 初始化仓库与运行环境

- **内容**：`backend/`、`frontend/`、`edge/`；Python `venv`；`requirements.txt`；`npm create vite@latest frontend -- --template vue-ts`；SQL Server 用 **Docker**：`docker run -e ACCEPT_EULA=Y -e MSSQL_SA_PASSWORD=... -p 1433:1433 mcr.microsoft.com/mssql/server:2022-latest`（或本机安装 SQL Server 2022）。
- **验证**：`python -c "import fastapi"`；`cd frontend && npm run dev`；能连上 SQL Server。
- **优先级**：P0。

### 2. SQL Server 表结构与 Article 模型

- **内容**：SQLAlchemy 模型 + Alembic 初迁移（或首版手写 SQL）；`articles` 按 `url` UNIQUE 去重 upsert。
- **验证**：插入/查询单条记录。
- **依赖**：步骤 1。
- **优先级**：P0。

### 3. 新闻数据接入 MVP（API 优先）

- **内容**：实现 **CommercialApiProvider**（按你采购的供应商文档：鉴权、分页、字段映射到 `articles`）；可选并列 **RssProvider** 用于开发期无 Key 时调试。关键词/语言过滤涉华（降千问调用量）。
- **验证**：库中有数据；换 Key 后仍只需改配置/适配器。
- **依赖**：步骤 2。
- **优先级**：P0。

### 4. FastAPI 基础与文章 API

- **内容**：`GET /api/articles`、`GET /api/articles/{id}`、`/docs`。
- **验证**：浏览器 JSON 正常。
- **依赖**：步骤 2–3。
- **优先级**：P0。

### 5. 通义千问事实抽取管线

- **内容**：DashScope 或 OpenAI 兼容接口；`LLM_MODEL=qwen-plus`；JSON 输出落 `extractions`。
- **验证**：指定 `article_id` 有 JSON 记录。
- **依赖**：步骤 4。
- **优先级**：P0。

### 6. 媒体可信度种子数据

- **内容**：`media_trust` 表种子数据；启动加载或迁移脚本。
- **验证**：查询 `bbc` 等分数。
- **依赖**：步骤 2。
- **优先级**：P0。

### 7. 多源检索与一致性

- **内容**：见 `feature-implementation.md`；SQL 查询 + 应用层 Jaccard。
- **验证**：三条同事件新闻一致性排序合理。
- **依赖**：步骤 5–6。
- **优先级**：P0。

### 8. 语义误导 + FakeScore

- **内容**：千问输出 `S`；按 `architecture.md` 合成；写 `scores`。
- **验证**：`reasons` 非空。
- **依赖**：步骤 7。
- **优先级**：P0。

### 9. 前端列表 + 详情（双端友好）

- **内容**：Vue 调 API；色值与触控尺寸符合 `ui-style-guide.md`；**手机竖屏自测**。
- **验证**：电脑 + 手机浏览器均可完成浏览。
- **依赖**：步骤 8。
- **优先级**：P0。

### 10. ECharts 舆情地图

- **内容**：先 mock `stats/map`，再接入聚合。
- **验证**：地图着色 + 手机不挤爆（可折叠）。
- **依赖**：步骤 9。
- **优先级**：P0。

### 11. 多源对比视图

- **内容**：`related` + 对比；手机 Tab。
- **依赖**：步骤 7、9。
- **优先级**：P1。

### 12. 传播路径示意图

- **内容**：ECharts graph 固定节点 + 「结构示意」文案；或静态图。
- **依赖**：步骤 9。
- **优先级**：P1。

### 13. 树莓派 5 边缘节点

- **内容**：`edge/sync.py`：定时 **拉取新闻**（与主站一致：优先调 **新闻 API** 或从局域网后端同步任务）、本地缓存、`alerts.log`；高风险 **POST 钉钉 Webhook**（`DINGTALK_WEBHOOK_URL`）；可选 SMTP、**GPIO LED**。不使用 Telegram。
- **验证**：断网有缓存；恢复可继续。
- **依赖**：步骤 3–8。
- **优先级**：P0。

### 14. 联调与演示脚本

- **内容**：`scripts/demo.ps1`：起 SQL Server、后端、前端；可选 SQL fixture。
- **验证**：**15 分钟**内讲完。
- **优先级**：P0。

### 15. 测试与 README

- **内容**：`pytest` + README：**SQL Server、DashScope Key、千问模型名、新闻数据 API 环境变量** 一键说明。
- **优先级**：P1。

---

## 与四周里程碑对应

| 周次 | 步骤 |
|------|------|
| 第 1 周 | 1–4（含新闻 API 适配器） |
| 第 2 周 | 5–6 |
| 第 3 周 | 7–8 |
| 第 4 周 | 9–14，15 |

---

## 依赖关系简图

```text
1 → 2 → 3 → 4 → 5 → 7 → 8 → 9 → 10
        ↘ 6 ↗
9 → 11 / 12
3–8 → 13
* → 14
```

---

## 风险与降级

- **地图难**：国家列表 + 条形图。
- **千问费用**：同文只抽一次；批量 sleep；关键样用 `qwen-max` 抽检。
- **双端工期紧**：先保证列表/详情手机可用，再拆 `/m` 路由。
