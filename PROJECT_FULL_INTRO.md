# TruthLens 项目全景说明（当前代码库完整介绍）

> 文档目的：对当前工作区的项目背景、目标、功能、技术栈、架构、接口、数据库、运行方式、实现现状与后续方向做一份集中、可交接的完整说明。
>
> 说明：工作区总文件数较多（含第三方依赖与构建产物）。本说明覆盖**项目自研代码、配置、文档、脚本**的完整职责；`node_modules`、`.venv`、`dist` 等目录属于外部依赖/构建产物，不逐文件展开。

---

## 1. 项目定位与背景

## 1.1 项目名称
- 中文：基于大模型与多源一致性验证的国际媒体涉华虚假信息智能识别系统
- 英文：LLM-based Cross-source Verification System for Detecting China-related Misinformation in International Media
- 简称：`TruthLens`

## 1.2 项目背景
- 针对“国际媒体涉华报道”中可能存在的事实偏差、来源单一、语义夸大等问题。
- 目标不是做“绝对真假判决”，而是输出可解释的风险评分（`FakeScore`）。
- 项目强调“可演示闭环”：
  1) 数据进入系统
  2) 大模型/规则抽取事实
  3) 多源一致性分析
  4) 综合评分
  5) 前端展示与边缘告警

## 1.3 目标用户与使用场景
- 主要：课程/竞赛评委、指导老师、答辩现场演示。
- 场景：
  - 浏览器查看高风险报道与解释；
  - 对单篇报道重算分析；
  - 在“工作流页面”直观看到节点化分析流程；
  - 边缘节点周期拉取高风险并推送告警。

---

## 2. 目标能力（功能概览）

项目当前实现围绕以下能力展开：

1. **数据采集**
   - 通过 `NewsAPI` 拉取新闻（MVP 路径）。
   - 入库时按 `url` 去重/更新。

2. **事实抽取**
   - 支持 `mock` 与 `dashscope` 两种模式（由 `LLM_MODE` 控制）。
   - 输出结构化事件 `events` 写入 `extractions`。

3. **多源一致性与语义分析**
   - 一致性：基于抽取地点重叠计算 `C`（MVP启发式）。
   - 语义误导：基于关键词启发式计算 `S`（MVP）。

4. **FakeScore 评分**
   - 按权重公式合成：`source_risk`、`consistency_risk`、`semantic_hype`。
   - 产出分档 `trusted / suspicious / high_risk`。

5. **可视化前端**
   - 首页列表、详情页、多源对比、传播路径示意。
   - 新增工作流页：显示文章分析工作流节点图与执行 trace。

6. **边缘告警**
   - `edge/sync.py` 拉取高风险文章并推送告警（钉钉优先）。
   - 支持 dry-run 与本地缓存去重。

---

## 3. 技术栈与运行环境

## 3.1 后端
- 语言/框架：`Python 3.11+`、`FastAPI`
- ORM/数据库：`SQLAlchemy 2` + `SQL Server 2022`（`pyodbc`）
- HTTP 客户端：`httpx`
- 配置管理：`pydantic-settings`

## 3.2 前端
- 框架：`Vue 3` + `Vite` + `TypeScript`
- 可视化：`ECharts 5`
- 路由：`vue-router`

## 3.3 边缘
- 脚本语言：Python
- 依赖：`requests`
- 运行环境：本机演示 / 树莓派5（计划）

## 3.4 智能体/工作流方向
- 当前落地：本地工作流引擎 + 工作流可视化页面。
- 目标深化：接入阿里百炼发布工作流（云端 Agent 分析）。

---

## 4. 项目目录与文件职责（自研部分）

## 4.1 根目录关键文件
- `README.md`：全栈启动与使用说明（Windows导向）。
- `run_all.bat`：一键启动脚本（启动 backend + frontend）。
- `PROJECT_FULL_INTRO.md`：本文件，全景说明。
- `guidance1.0.md` / `vibe_guide.md`：前期方法论与文档编写指导。

## 4.2 `memory-bank/`（项目基线文档）
- `prd.md`：需求目标与成功标准。
- `architecture.md`：架构与评分公式规范。
- `feature-implementation.md`：功能实现建议。
- `implementation-plan.md`：分阶段执行计划。
- `tech-stack.md`：技术选型与部署建议。
- `ui-style-guide.md`：UI策略与双端规范。
- `coding-standards.md`：代码规范。
- `system-prompt.md`：AI协作约束。
- `news-api-options.md`：新闻API成本与选型参考。

## 4.3 `backend/`
- `app/main.py`：FastAPI 入口，注册所有路由。
- `app/config.py`：环境变量配置（DB、LLM、钉钉、边缘密钥等）。
- `app/database.py`：引擎、会话、建库建表与种子数据初始化。
- `app/models/`：
  - `article.py`、`extraction.py`、`score.py`、`media_trust.py`
- `app/services/`：
  - `newsapi_client.py`：调用 NewsAPI
  - `ingestion.py`：新闻 upsert 入库
  - `extraction_service.py`：抽取（mock/dashscope）
  - `scoring_service.py`：评分计算与写库
  - `workflow_service.py`：文章分析工作流定义与执行 trace
- `app/api/routes/`：
  - `health.py`：健康检查
  - `ingest.py`：新闻拉取入库
  - `articles.py`：列表、详情、抽取、评分、related、reanalyze
  - `compare.py`：多文章对比
  - `stats.py`：地图统计
  - `edge.py`：边缘告警上报与钉钉转发
  - `workflow.py`：工作流定义与执行接口
- `scripts/self_test.py`：后端链路自测脚本。
- `requirements.txt`、`.env.example`、`docker-compose.yml`、`README.md`：依赖/配置/运行说明。

## 4.4 `frontend/`
- `src/main.ts`：应用入口
- `src/App.vue`：顶层布局与导航
- `src/router/index.ts`：路由定义
- `src/api/client.ts`、`src/api/types.ts`：接口请求与类型
- `src/pages/`：
  - `HomePage.vue`：首页列表+风险图
  - `ArticleDetailPage.vue`：详情+抽取+评分+相关内容
  - `ComparePage.vue`：多源对比
  - `PropagationPage.vue`：传播路径示意
  - `WorkflowPage.vue`：工作流结构与执行 trace 展示
- `src/components/`：
  - `RiskBadge.vue`、`ArticleCard.vue`
  - `RiskDistributionChart.vue`
  - `PropagationGraph.vue`
- `package.json`：前端脚本与依赖

## 4.5 `edge/`
- `sync.py`：边缘高风险同步与告警推送主脚本。
- `requirements.txt`：边缘依赖。
- `README.md`：边缘侧运行说明。

## 4.6 `improvement/`（评审与改进建议）
- `评委视角评估.md`
- `可执行改进路线图.md`
- `工程缺陷与验证清单.md`
- `LLM智能体工作流优化方案_通义DashScope.md`

## 4.7 `workflow/`（交接与百炼指南）
- `百炼工作流搭建指南.md`
- `对话交接与待办清单.md`

---

## 5. 核心业务流程（当前实现）

1. **采集与入库**
   - 调用 `POST /api/ingest/newsapi` 拉取一批新闻。
   - `ingestion.upsert_articles_from_newsapi()` 将新闻写入 `articles`。

2. **抽取**
   - 调 `POST /api/articles/{id}/extract` 或 `reanalyze`。
   - `extraction_service` 依据 `LLM_MODE`：
     - `mock`：本地规则抽取
     - `dashscope`：调用通义兼容接口抽取
   - 结果写 `extractions.events_json`。

3. **一致性/语义/评分**
   - 调 `POST /api/articles/{id}/score`。
   - `scoring_service` 读取文章与 extraction：
     - 计算媒体可信度 `T`
     - 计算一致性 `C`（MVP启发式）
     - 计算语义指数 `S`（MVP启发式）
     - 合成 `FakeScore` 与 `bucket`
   - 写入 `scores`。

4. **前端展示**
   - 首页/详情/对比/传播路径可视化呈现。
   - 工作流页通过 `/api/workflow/...` 展示节点与 trace。

5. **边缘告警**
   - `edge/sync.py` 拉取 `high_risk` 文章：
     - dry-run 只打印
     - 正式模式发送钉钉（或回退后端转发）

---

## 6. 后端 API 概览（当前路由）

- 健康：
  - `GET /health`

- 入库：
  - `POST /api/ingest/newsapi`

- 文章与分析：
  - `GET /api/articles`
  - `GET /api/articles/{id}`
  - `POST /api/articles/{id}/extract`
  - `POST /api/articles/{id}/reanalyze`
  - `GET /api/articles/{id}/extractions`
  - `POST /api/articles/{id}/score`
  - `GET /api/articles/{id}/score`
  - `GET /api/articles/{id}/related`

- 对比与聚合：
  - `GET /api/compare?ids=...`
  - `GET /api/stats/map`

- 边缘：
  - `POST /api/edge/alerts`

- 工作流：
  - `GET /api/workflow/article-analysis/definition`
  - `POST /api/workflow/article-analysis/run/{article_id}`

---

## 7. 数据库模型（当前实现）

## 7.1 `articles`
- 新闻原文与基础信息：`url/title/content/source/published_at/...`

## 7.2 `extractions`
- 每篇新闻的结构化抽取结果：`events_json`、`model`

## 7.3 `scores`
- 风险评分结果：`fake_score`、`bucket`、`reasons_json`、`components_json`

## 7.4 `media_trust`
- 媒体可信度表：`source_key` -> `trust_score`

---

## 8. 运行方式（开发/演示）

## 8.1 推荐：根目录一键启动
- `.\run_all.bat`
- 启动后访问：
  - 后端文档：`http://127.0.0.1:8089/docs`
  - 前端：`http://127.0.0.1:5173`
  - 工作流页：`/workflow`

## 8.2 手动启动
- backend：
  - `cd backend`
  - `.\.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8089`
- frontend：
  - `cd frontend`
  - `npm run dev`

## 8.3 后端自测
- `cd backend`
- `.\.venv\Scripts\python scripts\self_test.py`

---

## 9. 当前实现成熟度评估

## 9.1 已具备
- 端到端可演示闭环。
- 前后端主流程可运行。
- 工作流可视化页面已可展示“类似 Dify”节点图与执行步骤。

## 9.2 仍在优化中
- `run_all.bat` 在部分机器上双击后服务未稳定拉起（需继续排查 PATH/子窗口瞬退日志）。
- 一致性 `C` 与语义 `S` 目前仍是 MVP 启发式，需按 `memory-bank` 目标进一步增强。
- 百炼云端工作流尚未真正接入后端调用分支（目前是本地工作流引擎）。

---

## 10. 下一步重点（建议）

1. 修复/增强 `run_all.bat`：
   - 保留子窗口日志（`cmd /k` 或写 log 文件）。
   - 启动后轮询健康检查，失败给出明确报错。

2. 接入百炼发布工作流：
   - 配置 `analysis_mode=tongyi_agent`。
   - 在 `workflow_service` 新增调用云端工作流分支。
   - 将云端返回结构映射到 `extractions/scores/trace`。

3. 评分算法工程化：
   - 增加 pytest 覆盖边界与稳定性。
   - 强化 `C` 的时间窗与来源独立性口径。

---

## 11. 关于“无遗漏”的边界说明

本说明已覆盖当前仓库中所有**项目自研**目录与关键文件职责，并纳入现有文档、脚本、接口与实现现状。  
未逐文件展开的部分为外部依赖/自动产物（例如 `frontend/node_modules`、`backend/.venv`、`frontend/dist`），它们不构成项目业务设计本体。

