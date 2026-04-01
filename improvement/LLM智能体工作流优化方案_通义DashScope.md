## TruthLens：基于通义 DashScope 智能体/工作流的“复杂化”优化方案

> 目标：在不引入 Dify 的前提下，把当前“单次 LLM 调用”升级为 **可视化可配置的智能体工作流**，既增强技术深度，又保持与现有 `通义千问 + DashScope` 技术栈的一致性。

### 1. 平台选择与理由

- **推荐平台：阿里通义 DashScope 智能体 / 工作流能力**
  - 与项目现有栈完全对齐：`memory-bank/tech-stack.md` 与 `feature-implementation.md` 已指定 LLM 默认为通义千问（DashScope），环境变量中已有 `DASHSCOPE_API_KEY`、`LLM_MODEL` 等约定。
  - 国内竞赛/课程友好：账户、计费与实际部署更容易对齐学生/学校环境，避免多云混用。
  - 支持“Agent + Workflow”思路：DashScope 提供多轮对话、工具调用与函数调用等能力，可组合出类似 Dify 的工作流（感知 → 规划 → 工具调用 → 汇总）。
  - 对评委叙事自然：可以直接说“我们在阿里云通义千问平台上自建了一个用于涉华报道分析的智能体工作流，而不是简单地调一次大模型”。

> 说明：百度文心、智谱清言、和鲸等平台也提供 Agent/工作流，但会引入新一套 Key/SDK 与安全合规说明；在当前项目已深度绑定通义的前提下，引入第二家只为“复杂化”会被部分评委视为堆栈而非加深方法。

---

### 2. 目标：把“抽取 + 语义误导 + 一致性解释”升级为智能体工作流

当前实现中：
- `extraction_service._dashscope_extract_events()`：对单篇文章做结构化抽取，返回 `events`；
- `scoring_service.score_article()`：在本地根据 `T/C/S` 合成 FakeScore 与 reasons；
- 语义误导 `S` 与“多源一致性解释”仍在本地启发式（关键词/地点重叠）。

**优化方向**：将“对单篇报道的分析”改造为一个在 DashScope 上配置/封装的 **智能体工作流**，整体职责：
1. 接收文章（标题 + 正文）与若干候选对比报道（由后端从 SQL Server 取出传入）。
2. **子任务 1：事实抽取** —— 输出结构化事件。
3. **子任务 2：语义误导检测** —— 对标题 vs 正文给出 `S` 与原因列表。
4. **子任务 3：跨源一致性解释** —— 根据候选报道事实，给出“是否被多源支持”的自然语言解释与数值建议（供本地 `C` 使用）。
5. 汇总得到一个统一 JSON：
   - `events[]`
   - `semantic_mislead: { S, reasons[] }`
   - `consistency_view: { recommended_C, explanation }`

这样：
- **业务复杂度** 从单个 API 提示词 → 拆成清晰的“智能体工作流子任务”；
- **评委可视化**：在 DashScope 控制台中可以截图/展示 Workflow 图，让“智能体方案”一目了然；
- **工程上仍可降级**：若 Key 或平台不通，后端自动 fallback 到当前 mock/本地启发式逻辑。

---

### 3. 设计一个“通义智能体工作流”：任务拆分与接口形态

#### 3.1 工作流输入 / 输出约定

- **输入（由后端传入，单篇分析单次调用）**：
  - `article`: `{ "id", "title", "content", "source", "published_at" }`
  - `candidates`: `[{ "title", "content", "source", "published_at" }, ...]`（由后端按 ±7 天窗口与地点候选先筛选一批）
  - `media_trust_hint`: `{ "source_key": trust_score, ... }`（可选，用于解释时引用）

- **输出（供后端直接写入 `extractions` 和 `scores`）**：
  ```json
  {
    "events": [
      {
        "event_type": "protest",
        "locations": ["Beijing"],
        "dates": ["2026-04-01"],
        "participants": ["5000"],
        "claims": ["..."]
      }
    ],
    "semantic_mislead": {
      "S": 0.72,
      "reasons": [
        "Title uses collapse/crisis rhetoric inconsistent with neutral body text.",
        "Numbers in title are exaggerated compared to details."
      ],
      "signals": ["emotional_words", "numbers_mismatch"]
    },
    "consistency_view": {
      "recommended_C": 0.33,
      "supported_sources": ["Reuters", "AP"],
      "conflicting_sources": ["UnknownBlog"],
      "explanation": "Two independent high-trust sources report similar facts on time and scale, but one low-trust source exaggerates the numbers."
    }
  }
  ```

> 注：最终 `FakeScore` 仍在本地根据架构文档公式计算，DashScope 智能体负责的是“抽取 + S + C 的语义解释与建议值”。

#### 3.2 工作流内部子节点设计（通义侧）

1. **节点 A：事实抽取 Agent**
   - 模型：`qwen-plus`（temperature≈0.2）。
   - 职责：从 `article.title + content` 中抽取 `events` 列表。
   - 输出：`events[]`。

2. **节点 B：语义误导检测 Agent**
   - 模型：`qwen-plus` 或 `qwen-max`（按预算）。
   - 输入：标题 + 正文片段。
   - 输出：`S ∈ [0,1]` 与 `reasons[]`、`signals[]`。
   - 提示词重点：要求“仅输出 JSON”，“S 的含义是标题/措辞相对正文的夸大/误导程度”。

3. **节点 C：多源一致性解释 Agent**
   - 模型：`qwen-plus`。
   - 输入：`events`（来自 A）+ 候选 `candidates` 的抽象摘要 + `media_trust_hint`。
   - 输出：`recommended_C ∈ [0,1]`、`supported_sources[]`、`conflicting_sources[]` 与自然语言解释 `explanation`。
   - 提示词约束：`recommended_C` 要遵循“0=几乎无独立支持，1=至少三个独立可信来源一致”。

4. **节点 D：结果聚合器（工具/代码节点）**
   - 不必再次调用 LLM，只负责把 A/B/C 的 JSON 合并为统一输出。
   - 若某子节点失败，提供 fallback（如 S 用关键词启发式、C 用 overlap 启发式）。

---

### 4. 后端改造思路（如何接入这个工作流）

1. **新增配置开关**
   - 在 `backend/app/config.py` 中增加：
     - `analysis_mode: str = "local"`（可选值：`local`、`dashscope_workflow`）
     - `dashscope_workflow_id: str = ""`（在通义控制台创建工作流后填入）

2. **新建服务模块：`analysis_service.py`**
   - 入口函数：`run_article_analysis(db, article: Article, candidates: list[Article]) -> dict`
   - 当 `analysis_mode == "dashscope_workflow"`：
     - 构造上文所述输入 JSON；
     - 调用 DashScope Workflow API（兼容 OpenAI 格式或官方 SDK）；
     - 返回统一结果。
   - 当 `analysis_mode == "local"`：
     - 调用当前 `_mock_extract_events` + `_semantic_hype_score` + `_compute_consistency_risk` 的本地逻辑，拼同样结构的输出（便于前后端复用）。

3. **改造现有 `extract_and_upsert` / `score_article`**
   - 将“抽取 + S + C”的核心逻辑迁移到 `analysis_service`，确保：
     - `Extraction.events_json` 写入来自工作流的 `events[]`；
     - `Score.components_json` 写入 `source_risk / consistency_risk / semantic_mislead`（S 取自工作流输出）；
     - `Score.reasons_json` 中附加来自工作流的解释文本（至少一条来自 `semantic_mislead.reasons`，一条来自 `consistency_view.explanation`）。

4. **前端无需大改，只需展示更多解释字段**
   - `ArticleDetailPage.vue` 中 `components` 的展示可以增加：
     - `semantic_mislead.S`
     - `semantic_mislead.reasons`
     - `consistency_view.recommended_C` / `supported_sources` / `conflicting_sources`
   - 评委会很容易看到“这是 AI 工作流的结果，而不是一堆黑盒数字”。

---

### 5. 评委叙事建议（站在讲 PPT 的角度）

在答辩中，你可以这样讲这一块：

- **一句话概括**：  
  “我们不是只调用了一次大模型，而是在通义千问平台上配置了一条智能体工作流，把一篇涉华报道拆成事实抽取、语义误导检测、多源一致性解释三个子任务，然后再由本地评分模型合成 FakeScore。”

- **平台选择理由**：  
  “因为整体栈都在阿里侧（通义千问 + 钉钉 + SQL Server on Windows），我们没有再引入新的云厂商，而是在 DashScope 上自建了工作流，实现类 Dify 的多节点 Agent 能力。”

- **演示方式**：  
  1. 打开 DashScope 工作流图（节点 A/B/C/D）；  
  2. 选一篇高风险样本，在前端详情页展示 `events` + `reasons` + `components`；  
  3. 点开 Postman 或 Swagger 一眼看 JSON 输出结构，证明前后端协议清晰。

---

### 6. 后续可扩展点（如需再“卷一点”）

- 为不同类别的涉华报道（经济/外交/社会）配置不同工作流分支（在通义侧根据 `event_type` 路由到不同 Agent）。
- 利用 DashScope 的函数调用机制，让工作流直接调用你后端提供的“小工具 API”（例如获取 media_trust、获取候选文章摘要），形成闭环。
- 增加一个“解释评分对比器 Agent”：检查本地算出的 FakeScore 与工作流建议是否一致，给出“模型自评”，作为研究亮点。  

> 如果你希望，我可以在下一步直接帮你：  
> 1）补 `config`/`analysis_service` 的代码骨架；2）写好给 DashScope 的工作流 JSON/PROMPT 模板（可以直接拷到控制台中创建工作流）。 

