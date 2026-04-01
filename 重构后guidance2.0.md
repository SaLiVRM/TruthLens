````md
# TruthLens 重构版项目功能说明（Vibe Coding Guide）

> 目标：本文件用于指导基于当前代码仓库进行系统级重构，使项目从“后端分析系统”升级为“用户驱动的智能舆情分析平台”。  
> 要求：代码生成工具（如 Cursor）应严格依据本文件进行模块划分、接口设计与前后端实现。

---

# 一、系统总体定位

TruthLens 是一个面向“国际涉华新闻”的智能分析平台，提供：

- 用户驱动的新闻分析能力（单篇 / 多源）
- 自动化新闻门户与风险评估
- 可视化舆情态势大屏
- 边缘节点实时告警
- AI + 小模型融合分析能力

系统采用三端架构：

```text
用户端（User System）
大屏端（Dashboard System）
边缘端（Edge System）
````

---

# 二、系统整体架构

```text
Frontend (Vue3)
├── 用户端 UI
├── 大屏端 UI
└── 管理/配置界面

Backend (FastAPI)
├── 用户系统模块
├── 新闻与分析模块
├── 大屏数据接口
├── 工作流与AI模块
└── 边缘通信模块

AI Layer
├── LLM（通义/Mock）
├── 小模型（分类模型）
└── 数据集支持

Edge Layer
└── Raspberry Pi 节点 + 告警系统
```

---

# 三、用户端功能设计（User System）

---

## 3.1 用户系统模块

### 功能

* 用户注册
* 用户登录（JWT认证）
* 用户信息获取
* 用户登出

### 数据库设计

```sql
users
- id
- username
- password_hash
- created_at
```

---

## 3.2 新闻门户（被动入口）

### 功能描述

展示来自 NewsAPI 的新闻列表，作为系统主入口。

### 页面结构

```text
新闻卡片：
- 标题
- 图片
- 摘要
- 来源
- 发布时间
```

### 行为

* 点击新闻 → 跳转分析页

### 后端接口

```http
GET /api/articles
```

---

## 3.3 新闻分析页（核心页面）

### 输入来源

* 来自新闻门户点击

---

### 页面布局（必须实现左右分屏）

```text
左侧：
- 新闻正文（后端抓取解析）
- 原文链接跳转按钮

右侧：
- AI摘要
- FakeScore（数值 + 等级）
- 风险解释（reasons）
- 语义分析（情绪 / 夸张 / 煽动）
- 相关推荐新闻
- 可展开：分析流程（workflow trace）
```

---

### 后端接口

```http
GET /api/articles/{id}
GET /api/articles/{id}/content
GET /api/articles/{id}/score
GET /api/articles/{id}/related
```

---

## 3.4 单篇新闻分析（主动入口）

### 功能描述

用户输入 URL 或文本，系统执行完整分析流程。

---

### 输入

```json
{
  "url": "...",
  "text": "..."
}
```

---

### 输出

```json
{
  "summary": "...",
  "fake_score": 75,
  "risk_level": "high_risk",
  "reasons": [],
  "events": [],
  "related": []
}
```

---

### 后端接口（必须新增）

```http
POST /api/analyze
```

---

### 内部流程

```text
输入 → 抽取 → 多源分析 → 语义分析 → 评分 → 返回
```

---

## 3.5 多源新闻分析

### 功能描述

用户输入多个新闻 URL 或文本，系统进行对比分析。

---

### 输入

```json
{
  "items": ["url1", "url2", "..."]
}
```

---

### 输出

```json
{
  "same_event": true,
  "differences": [],
  "conflicts": [],
  "ranking": []
}
```

---

### 后端接口

```http
POST /api/compare
```

---

## 3.6 个人中心（用户资产模块）

---

### 功能模块

#### 1. 浏览历史

```text
记录用户访问过的新闻
```

---

#### 2. 收藏功能

```text
用户可收藏新闻
```

---

#### 3. 分析记录（核心）

```text
用户主动分析的历史记录
- 输入内容
- FakeScore
- 时间
```

---

### 数据库设计

```sql
user_history
- user_id
- article_id
- viewed_at

user_favorites
- user_id
- article_id

analysis_history
- user_id
- input_text
- result_json
- created_at
```

---

# 四、大屏端功能设计（Dashboard System）

---

## 4.1 大屏总体设计

大屏为“可配置数据驾驶舱”，支持用户选择展示模块。

---

## 4.2 图表组件库（必须实现为模块化组件）

---

### A. 全局态势类

#### 1. 全球分布图

* 类型：Geo Map
* 数据：国家 → 新闻数量 / 平均风险

---

#### 2. 风险趋势

* 类型：折线图
* 数据：时间 → FakeScore

---

#### 3. 热点事件趋势

* 类型：多折线
* 数据：topic → 时间趋势

---

### B. 结构分析类

#### 4. 媒体风险排行

* 类型：柱状图

---

#### 5. 媒体可信度 vs 实际风险

* 类型：散点图

---

#### 6. 语义风险分布

* 类型：饼图

---

#### 7. 一致性分布

* 类型：直方图

---

### C. 内容类

#### 8. 关键词云

* 类型：WordCloud

---

#### 9. 高风险新闻滚动榜

* 类型：列表

---

#### 10. 传播路径图

* 类型：Graph

---

### D. AI洞察类

#### 11. AI总结

输出：

```text
- 当前舆情重点
- 高风险领域
```

---

#### 12. AI建议

```text
- 风险提示
- 关注建议
```

---

## 4.3 可配置大屏（必须实现）

---

### 功能

用户选择展示哪些图表：

```text
☑ 地图
☑ 趋势
☑ 媒体排行
☑ 关键词云
```

---

### 实现方式

前端：

```text
使用 v-if 控制组件显示
```

后端（可选）：

```sql
dashboard_config
- user_id
- config_json
```

---

# 五、边缘端设计（Edge System）

---

## 5.1 树莓派节点（Edge Node）

---

### 功能

* 定时拉取高风险新闻
* 本地缓存
* 触发告警

---

### 执行逻辑

```text
每N分钟：
→ 调用后端接口
→ 获取 high_risk 新闻
→ 去重
→ 推送告警
```

---

## 5.2 钉钉机器人告警

---

### 触发条件

```text
FakeScore > 阈值
```

---

### 推送内容

```text
标题
风险等级
原因
链接
```

---

## 5.3 边缘状态展示（大屏联动）

---

### 内容

```text
Node状态：
- 是否在线
- 今日处理数量
- 告警数量
```

---

# 八、关键新增接口汇总（必须实现）

```http
POST /api/analyze
GET /api/articles/{id}/content
POST /api/user/login
POST /api/user/register
GET /api/user/history
GET /api/user/favorites
GET /api/user/analysis
```

---

# 九、开发优先级（必须遵守）

---

## 第一阶段（核心功能）

* 新闻门户
* 分析页（左右分屏）
* /api/analyze

---

## 第二阶段（用户系统）

* 登录注册
* 个人中心
* 分析记录

---

## 第三阶段（大屏）

* 基础图表
* 可配置面板

---

## 第四阶段（加分项）

* 树莓派节点
* 钉钉告警
* 小模型训练

---

# 十、最终目标

构建一个：

```text
可交互 + 可解释 + 可扩展 + 可展示
```

的智能舆情分析系统，而非单一算法服务。

```
```
下面按你提出的三个问题分别给出**可直接落地的步骤级方案**，并且明确它们在你项目中的作用与接入方式。

---

# 一、本地模型训练 / 微调（从 NewsAPI → 数据集 → 训练 → 接入系统）

你的目标不是做“很强的模型”，而是：

> **构建一个“可解释 + 可展示”的小模型能力，用于增强 FakeScore 与提升竞赛说服力**

---

## 1️⃣ 总体架构（你要实现什么）

```text
NewsAPI数据 → 清洗 → 人工/半自动标注 → 数据集
→ 训练分类模型（BERT）
→ 输出：风险类别（fake/suspicious/trusted）
→ 接入 scoring_service
```

---

## 2️⃣ 第一步：数据获取（你已经有一半了）

你已有：

* `newsapi_client.py`
* `ingestion.py`

---

### ✔ 新增脚本：导出训练数据

在 `backend/scripts/` 下新增：

```python
# export_dataset.py

from app.database import SessionLocal
from app.models.article import Article
import json

db = SessionLocal()

articles = db.query(Article).limit(2000).all()

data = []
for a in articles:
    data.append({
        "text": a.content,
        "source": a.source,
        "title": a.title
    })

with open("dataset_raw.json", "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)
```

---

## 3️⃣ 第二步：数据标注（关键）

你必须有标签，否则无法训练。

---

### ✔ 标注方式（推荐三种）

#### 方式A（最推荐，简单可控）

手动标注 300~800 条：

```json
{
  "text": "...",
  "label": "fake"  // fake / suspicious / trusted
}
```

---

#### 方式B（半自动）

用你现有的 FakeScore：

```text
score > 70 → fake
40~70 → suspicious
<40 → trusted
```

👉 然后人工修正一部分

---

#### 方式C（增强）

结合：

* source（媒体可信度）
* semantic hype

---

## 4️⃣ 第三步：训练模型（核心步骤）

推荐使用：

* HuggingFace Transformers

---

### ✔ 安装依赖

```bash
pip install transformers datasets torch scikit-learn
```

---

### ✔ 训练代码（最小可用版本）

```python
from datasets import Dataset
from transformers import BertTokenizer, BertForSequenceClassification, Trainer, TrainingArguments
import torch
import json

# 读取数据
with open("dataset_labeled.json", "r", encoding="utf-8") as f:
    data = json.load(f)

texts = [d["text"] for d in data]
labels_map = {"trusted": 0, "suspicious": 1, "fake": 2}
labels = [labels_map[d["label"]] for d in data]

dataset = Dataset.from_dict({"text": texts, "label": labels})

tokenizer = BertTokenizer.from_pretrained("bert-base-uncased")

def tokenize(example):
    return tokenizer(example["text"], truncation=True, padding="max_length")

dataset = dataset.map(tokenize)

model = BertForSequenceClassification.from_pretrained("bert-base-uncased", num_labels=3)

training_args = TrainingArguments(
    output_dir="./model",
    per_device_train_batch_size=8,
    num_train_epochs=2,
)

trainer = Trainer(
    model=model,
    args=training_args,
    train_dataset=dataset,
)

trainer.train()
```

---

## 5️⃣ 第四步：模型推理（部署）

保存模型后：

```python
from transformers import pipeline

clf = pipeline("text-classification", model="./model")

def predict(text):
    return clf(text)
```

---

## 6️⃣ 第五步：接入你的系统（关键）

在 `scoring_service.py` 中加入：

```python
ml_result = predict(article.content)

ml_score_map = {
    "trusted": 0,
    "suspicious": 50,
    "fake": 90
}

ml_score = ml_score_map[ml_result]
```

---

## ✔ 最终融合公式

```text
FakeScore =
  0.4 * 规则评分 +
  0.3 * LLM分析 +
  0.3 * ML模型
```

---

## ✔ 这个模型的“竞赛价值”

你可以这样说：

```text
我们构建了一个涉华新闻标注数据集，并训练了一个文本分类模型，用于辅助风险评估，实现了规则、LLM与监督学习的融合。
```

---

# 二、通义工作流（百炼）一步一步搭建

你的目标：

> **把“分析流程”变成“可视化AI工作流”**

---

## 1️⃣ 工作流结构（你要实现的）

```text
输入 → 抽取 → 检索 → 分析 → 输出
```

---

## 2️⃣ 在百炼创建流程（步骤）

---

### Step 1：创建工作流

* 进入百炼控制台
* 新建 → 工作流（Workflow）
* 类型：对话型 / 流程型（选流程型）

---

### Step 2：添加节点（按顺序）

---

#### ✔ 节点1：输入节点

```text
输入参数：
- text
- url
```

---

#### ✔ 节点2：LLM抽取

Prompt：

```text
请从以下新闻中提取：
- 事件
- 时间
- 地点
- 参与方
输出JSON
```

---

#### ✔ 节点3：知识库检索（可选）

* 接入你上传的新闻库

---

#### ✔ 节点4：一致性分析

Prompt：

```text
对比多个来源，判断是否存在冲突或不一致
```

---

#### ✔ 节点5：风险评分

Prompt：

```text
请给出FakeScore（0-100），并说明原因
```

---

#### ✔ 节点6：输出节点

```json
{
  "summary": "...",
  "score": "...",
  "reason": "..."
}
```

---

## 3️⃣ DSL本质（你不用精通）

你只要知道：

```text
节点 = 一个步骤
连线 = 数据流
```

---

## 4️⃣ 接入你的后端

你只需要：

```python
call_dashscope_workflow(api_key, input_text)
```

替换：

```text
extraction_service + scoring_service
```

---

## ✔ 建议

保留：

* 本地逻辑（兜底）
* 通义工作流（展示）

---

# 三、钉钉机器人告警（完整步骤）

---

## 1️⃣ 创建钉钉机器人

---

### Step 1：

* 打开钉钉群
* 群设置 → 机器人 → 添加机器人
* 选择“自定义机器人”

---

### Step 2：

获取：

```text
Webhook URL
Secret（可选）
```

---

## 2️⃣ 后端发送消息

---

### ✔ Python 示例

```python
import requests
import time
import hashlib
import hmac
import base64
import urllib.parse

def send_dingding(msg):
    webhook = "你的webhook"

    data = {
        "msgtype": "text",
        "text": {
            "content": msg
        }
    }

    requests.post(webhook, json=data)
```

---

## 3️⃣ 集成到你的系统

在 `edge/sync.py`：

```python
if fake_score > 70:
    send_dingding(f"""
高风险新闻预警！
标题：{title}
风险值：{score}
原因：{reason}
链接：{url}
""")
```

---

## 4️⃣ （加分）通义智能体 + 钉钉

---

### 流程：

```text
百炼Agent → 发布 → 绑定钉钉
```

---

### 功能：

* 用户在钉钉输入：
  “分析这篇新闻”

* 返回：
  分析结果

---

## ✔ 推荐你最终方案

| 功能   | 实现      |
| ---- | ------- |
| 自动告警 | Webhook |
| 智能问答 | 通义Agent |

---

# 四、最终总结（非常重要）

---

## 你现在拥有三层AI能力：

---

### 1️⃣ 小模型（你训练的）

→ 分类能力（加分）

---

### 2️⃣ LLM（通义）

→ 理解与解释

---

### 3️⃣ 工作流

→ 可视化推理过程

---

### 4️⃣ 边缘节点（树莓派）

→ 实时监测 + 告警

---

## 👉 这在评委眼里是：

```text
完整AI系统（而不是简单调用API）
```

---
