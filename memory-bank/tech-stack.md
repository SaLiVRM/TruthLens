# 技术栈配置文档

> 对齐 `guidance1.0.md`，并结合当前团队：**通义千问 API**、**SQL Server**、**树莓派 5**、**国内可用告警**。

---

## 新闻数据从哪来：RSS 是什么？你更适合哪种？

### RSS 一句话

**RSS** 是一种「网站主动提供的订阅列表」：媒体把**最新文章标题、链接、摘要**放在一个固定 URL 上（XML 格式）。你的程序定时访问这个 URL，就能知道「又发了什么」，**不必**自己写爬虫翻整站。它仍然需要你为每个媒体找到它的 RSS 地址，并自己处理正文（有的只有摘要）。

### 本项目的理想模式（与你的期望对齐）

你**不打算**自己维护一堆爬虫去抓全网，而是希望 **购买第三方已经整理好的新闻数据服务**，通过 **HTTP API** 拉取结构化条目（标题、正文或摘要、来源、时间、链接等），再进入本系统的「千问抽取 → 多源核验 → 评分 → 告警」流程。

**结论**：在工程上把 **「付费/签约的新闻数据 API」作为首选数据源**；**RSS 或少量页面解析**仅作为 **备选、开发调试用、或 API 未覆盖时的补充**。实现上采用 **适配器模式**：`NewsIngestionProvider` 接口，下面挂 `CommercialApiProvider`、`RssProvider` 等实现，统一写入 `articles` 表。

### 选购第三方 API 时要注意什么（避免踩坑）

- **授权范围**：是否允许用于课程/竞赛、是否禁止再分发全文；条款里对「分析」「展示」的要求。
- **覆盖度**：是否包含你关心的 **国际媒体 / 涉华关键词**；是否支持按关键词、语言、时间过滤（省千问费用）。
- **接口形态**：REST JSON、GraphQL、流式推送等；是否有 **官方 Python SDK**。
- **预算**：按调用次数、按条数、包月包年不等；开发期可先用 **免费档 + 少量 RSS** 调通链路，再切正式 Key。

**类型举例（不构成采购建议，以你实际检索与合同为准）**：国际聚合类新闻 API（如各类 News API 服务）、媒体监测/舆情数据服务商提供的接口等。选定供应商后，把其 **Base URL、鉴权方式、字段映射** 写进 `docs/news-provider.md`（或 README 一节），代码里只读环境变量。

**经济型服务商对比（免费档、入门付费、RSS 组合策略）**：见同目录 **`news-api-options.md`**（价格与条款以官网为准）。

---

## 通义千问（Qwen）API 选型建议

在 **阿里云百炼（DashScope）** 开通 API，使用 OpenAI 兼容模式或 DashScope SDK 均可。控制台里 **模型名称以当前页面为准**（会随版本更新），下表为选型逻辑：

| 场景 | 推荐模型档位 | 说明 |
|------|----------------|------|
| **默认主力（事实抽取 + JSON + 语义分）** | **Qwen-Plus 档**（如控制台中的 `qwen-plus` 或带版本后缀的 Plus 系列） | 效果、速度、成本最均衡，适合每天要跑大量新闻解析。 |
| **答辩/演示追求「最稳、最聪明」** | **Qwen-Max 档**（如 `qwen-max`） | 复杂推理、长文本、指令遵循更好；单价更高，适合抽检或关键样本。 |
| **批量预跑、调试用、成本敏感** | **Qwen-Turbo / Flash 档**（如 `qwen-turbo`、轻量 Flash） | 更快更便宜；若 JSON 偶发格式错误，可对失败条用 Plus 重试一次。 |

**实践建议**：  
- 环境变量 `LLM_MODEL=qwen-plus`（或你在控制台复制的准确模型 ID）作为默认。  
- 抽取任务需要 **稳定 JSON**：温度调低（如 `0.2`），并在 prompt 里要求「仅输出 JSON」。  
- 若同一篇文要抽两次（抽取 + 语义），可 **同一模型两次调用**，或第二次用略强模型（Max）只做短文本，由你方在成本与效果间折中。

**与 guidance 原文**：原方案写「GPT/Claude/Deepseek」；本项目统一为 **通义千问**，便于国内结算与文档。

---

## 推荐技术栈（总表）

| 层级 | 技术 | 说明 |
|------|------|------|
| 后端 | **Python 3.11** + **FastAPI** | 异步 HTTP、OpenAPI 文档 |
| 数据采集 | **首选：第三方新闻数据 API**（HTTP 调用，按供应商文档） | 你方采购的整理好的新闻源；系统内用适配器拉取并写入 `articles` |
| 采集（备选） | `requests`、`feedparser`、`BeautifulSoup` | 公开 **RSS** 或少量 HTML；用于开发调试、或 API 未覆盖的源 |
| AI | **阿里云 DashScope 通义千问 API** | 见上表；`DASHSCOPE_API_KEY` 或兼容 OpenAI 的 `base_url`+`api_key` |
| 备用 | **Ollama 本地 Qwen**（可选） | 断网演练：如 `qwen2.5` 等本地模型 |
| 数据库 | **SQL Server 2022** | 你熟悉 SQL Server 思维；Windows 环境部署方便；演示期用本机 SQL Server 即可。 |
| ORM | **SQLAlchemy 2.0** + **Alembic** | 迁移与类型友好；驱动用 **pyodbc**（配合机器已安装的 ODBC Driver）。 |
| 缓存 | 进程内 `dict` + TTL | MVP 可不引入 Redis |
| 边缘 | **树莓派 5（4GB）** + **Raspberry Pi OS 64-bit Bookworm** | 见下文配件清单 |
| 前端 | **Vue 3** + **Vite** + **ECharts 5** | **优先一套响应式**；必要时拆两套界面（见 `ui-style-guide.md`） |
| 告警 | **钉钉群机器人 Webhook（默认）** | 与阿里云/通义同一国内生态，接入简单；见下节 |

---

## 告警方案：默认用钉钉即可

你没做过告警也没关系：**钉钉自定义机器人 = 给一个 HTTPS 地址，你的程序用 POST 发一段 JSON，群里就出现一条消息**。这就是全部核心，和「会不会运维」无关。

**为什么默认选钉钉**：与 **通义千问 / 阿里云** 同属国内常用组合；答辩时手机装钉钉就能当场看到推送，演示路径短。

### 首次接入（5 分钟级）

1. 建一个 **钉钉群**（可只有你 + 小号，或课程小组群）。
2. 群设置 → **智能群助手** / **机器人** → **添加机器人** → 选 **自定义**（通过 Webhook 接入）。
3. 复制 **Webhook 地址**（形如 `https://oapi.dingtalk.com/robot/send?access_token=...`）。
4. 后端或 `edge/` 脚本里：当 `FakeScore` 超过阈值时，`requests.post(webhook, json={"msgtype":"text","text":{"content":"TruthLens 高风险：..."}})`（具体字段以钉钉当前文档为准，一般为 `msgtype` + `text`/`markdown`）。
5. 把 Webhook 放进 **环境变量** `DINGTALK_WEBHOOK_URL`，**不要**写进代码仓库。若机器人开启了 **加签**，再把 `secret` 放进环境变量，按钉钉文档算签名后一并 POST。

### 可选补充（非必须）

| 方式 | 说明 |
|------|------|
| 企业微信 Webhook | 与钉钉二选一即可，不必两个都做 |
| 邮件 SMTP | 无群时备用 |
| 本地 `alerts.log` + **GPIO 灯/蜂鸣** | 展台物理展示用，与钉钉并行不冲突 |

**推荐组合**：**钉钉一条链路打通**；开发调试可只看日志，答辩前再确认 Webhook 能收到消息。

环境变量：**`DINGTALK_WEBHOOK_URL`**（必填用于推送）；可选 `DINGTALK_SECRET`（加签时）。

---

## 树莓派 5（4GB）配件与展示建议

你已具备：板子、外壳、充电器。为 **稳定运行与展示效果**，建议补充：

| 配件 | 优先级 | 说明 |
|------|--------|------|
| **官方 Active Cooler（主动散热器）** | **强烈建议** | Pi 5 高负载发热大，长时间跑采集/定时任务必备，避免降频卡顿 |
| **高质量 microSD**（A2，64GB+） | **强烈建议** | 如 Samsung Pro Endurance / SanDisk Extreme；系统与日志更稳 |
| **micro HDMI → HDMI 线** | 演示必备 | 接显示器或投影仪展示大屏或本地浏览器 |
| **电源** | 核对 **5V 5A（27W）** 官方规格 | Pi 5 对供电敏感；若现有充电器不足 5A，建议换官方或同规格 |
| **网线** 或 **稳定 WiFi** | 建议 | 边缘节点拉 **新闻 API**、访问局域网 API 时更稳 |
| **便携显示器**（可选） | 加分 | 展台不依赖教室投影时，可独立展示 |
| **USB 转接**（可选） | 按需 | USB-A 键盘鼠标、U 盘拷数据 |
| **GPIO 套件**（LED + 电阻 + 蜂鸣器模块） | 可选 | 高风险时闪灯/短鸣，**评委一眼能看懂「边缘告警」** |

**存储**：若追求更稳，可用 **USB 移动 SSD** 装系统或只存日志（需按官方文档配置 USB 启动；课设可用 SD 即可）。

---

## 版本锁定（建议写进 README）

- Python：**3.11.x**
- Node.js：**20 LTS**
- SQL Server：**2022**（本机安装或 Docker）
- Vue：**3.4+**
- FastAPI：**0.115+**

---

## 环境与密钥（`.env`，勿提交 Git）

- `DASHSCOPE_API_KEY`（或兼容 OpenAI 的 `OPENAI_API_KEY` + `OPENAI_BASE_URL` 指向百炼）
- `LLM_MODEL`（如 `qwen-plus`）
- `DATABASE_URL`（如 `mssql+pyodbc://sa:YourStrong@Pass@localhost:1433/truthlens?driver=ODBC+Driver+18+for+SQL+Server&TrustServerCertificate=yes`）
- 告警：**`DINGTALK_WEBHOOK_URL`**（默认）；可选 `DINGTALK_SECRET`（加签）、`SMTP_*`（备用）
- `EDGE_SHARED_SECRET`：边缘调用后端可选 Header 校验
- **新闻数据 API（按你购买的供应商设置）**：如 `NEWS_API_BASE_URL`、`NEWS_API_KEY`、或对方要求的 `Authorization` 格式；名称以实际对接为准

---

## 必须避免

- Python 2.x、在代码中硬编码密钥。
- 将核心业务逻辑只写在 prompt 里、不落库、不可复现。
