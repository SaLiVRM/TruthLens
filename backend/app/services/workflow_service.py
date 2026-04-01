from __future__ import annotations

from dataclasses import asdict, dataclass
from time import perf_counter
from typing import Any

from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.article import Article
from app.services.extraction_service import extract_and_upsert
from app.services.scoring_service import score_article, _compute_consistency_risk, _semantic_hype_score


@dataclass
class WorkflowNode:
    id: str
    label: str
    kind: str
    description: str


@dataclass
class WorkflowEdge:
    from_id: str
    to_id: str


@dataclass
class WorkflowDefinition:
    id: str
    name: str
    nodes: list[WorkflowNode]
    edges: list[WorkflowEdge]


WORKFLOW_DEFINITION = WorkflowDefinition(
    id="article_analysis",
    name="TruthLens 文章分析工作流",
    nodes=[
        WorkflowNode(
            id="ingestion",
            label="数据采集 / 入库",
            kind="system",
            description="从 NewsAPI / RSS 等来源写入 articles 表（此步通常由定时任务完成）。",
        ),
        WorkflowNode(
            id="extraction",
            label="事实抽取 (LLM/Mock)",
            kind="llm",
            description="对标题+正文进行事件抽取，结果写入 extractions 表。",
        ),
        WorkflowNode(
            id="semantic",
            label="语义误导分析",
            kind="analysis",
            description="基于标题与正文估算语义误导指数 S（当前为可解释启发式，后续可替换为通义千问工作流）。",
        ),
        WorkflowNode(
            id="consistency",
            label="多源一致性计算",
            kind="analysis",
            description="在 SQL Server 中对比其他抽取结果，计算多源一致性 C。",
        ),
        WorkflowNode(
            id="scoring",
            label="FakeScore 汇总评分",
            kind="scoring",
            description="根据 T(媒体可信度)、C(多源一致性)、S(语义误导) 合成 FakeScore 并写入 scores 表。",
        ),
        WorkflowNode(
            id="edge_alert",
            label="边缘告警 / 钉钉",
            kind="edge",
            description="树莓派定时拉取高风险文章并通过钉钉 Webhook/后端 /api/edge/alerts 推送告警。",
        ),
    ],
    edges=[
        WorkflowEdge(from_id="ingestion", to_id="extraction"),
        WorkflowEdge(from_id="extraction", to_id="semantic"),
        WorkflowEdge(from_id="extraction", to_id="consistency"),
        WorkflowEdge(from_id="semantic", to_id="scoring"),
        WorkflowEdge(from_id="consistency", to_id="scoring"),
        WorkflowEdge(from_id="scoring", to_id="edge_alert"),
    ],
)


def get_workflow_definition() -> dict[str, Any]:
    """返回前端可视化用的静态工作流定义。"""
    return {
        "id": WORKFLOW_DEFINITION.id,
        "name": WORKFLOW_DEFINITION.name,
        "nodes": [asdict(n) for n in WORKFLOW_DEFINITION.nodes],
        "edges": [asdict(e) for e in WORKFLOW_DEFINITION.edges],
    }


def run_article_workflow(db: Session, article: Article) -> dict[str, Any]:
    """
    对单篇文章运行一次“分析工作流”。
    说明：
    - 实际写库行为仍委托给既有的 extract_and_upsert / score_article，保持业务一致性。
    - 此函数额外返回一个 trace，方便前端展示“工作流执行路径与耗时”。
    """
    trace: list[dict[str, Any]] = []
    settings = get_settings()
    mode = (settings.analysis_mode or "local").lower().strip()

    if mode == "tongyi_agent":
        trace.append(
            {
                "node_id": "tongyi_cloud",
                "label": "百炼工作流（云端）",
                "status": "skipped",
                "duration_ms": 0,
                "output": {
                    "analysis_mode": mode,
                    "tongyi_workflow_url_configured": bool(settings.tongyi_workflow_url),
                    "note": "已启用 tongyi_agent：请在 config 中配置 tongyi_workflow_url 后接入 HTTP 调用；当前仍执行本地抽取与评分作为兜底。",
                },
            }
        )

    # 节点：extraction
    t0 = perf_counter()
    updated, model_name = extract_and_upsert(db, article)
    t1 = perf_counter()
    trace.append(
        {
            "node_id": "extraction",
            "label": "事实抽取",
            "status": "ok",
            "duration_ms": int((t1 - t0) * 1000),
            "output": {
                "updated": updated,
                "model": model_name,
            },
        }
    )

    # 节点：semantic（当前使用本地可解释启发式，与 scoring_service 对齐）
    t2 = perf_counter()
    text = f"{article.title}\n{article.content}"
    S = _semantic_hype_score(text)
    t3 = perf_counter()
    trace.append(
        {
            "node_id": "semantic",
            "label": "语义误导分析",
            "status": "ok",
            "duration_ms": int((t3 - t2) * 1000),
            "output": {
                "S": round(S, 4),
                "strategy": "keyword_hype_heuristic",
            },
        }
    )

    # 节点：consistency（与 scoring_service._compute_consistency_risk 对齐）
    t4 = perf_counter()
    C, consistency_risk, overlap_count = _compute_consistency_risk(db, article)
    t5 = perf_counter()
    trace.append(
        {
            "node_id": "consistency",
            "label": "多源一致性",
            "status": "ok",
            "duration_ms": int((t5 - t4) * 1000),
            "output": {
                "C": round(C, 4),
                "consistency_risk": round(consistency_risk, 4),
                "overlap_count": overlap_count,
            },
        }
    )

    # 节点：scoring（写 scores 表）
    t6 = perf_counter()
    score_out = score_article(db, article)
    t7 = perf_counter()
    trace.append(
        {
            "node_id": "scoring",
            "label": "FakeScore 汇总",
            "status": "ok",
            "duration_ms": int((t7 - t6) * 1000),
            "output": {
                "fake_score": round(float(score_out["fake_score"]), 4),
                "bucket": score_out["bucket"],
            },
        }
    )

    # 边缘告警节点在此处不直接调用外部 Webhook，仅在 trace 中标记为“由 edge/sync.py 周期性执行”。
    trace.append(
        {
            "node_id": "edge_alert",
            "label": "边缘告警（树莓派）",
            "status": "deferred",
            "duration_ms": 0,
            "output": {
                "note": "实际告警由 edge/sync.py 定时任务根据 scores 表中的 high_risk 记录触发。",
            },
        }
    )

    return {
        "workflow_id": WORKFLOW_DEFINITION.id,
        "article_id": article.id,
        "trace": trace,
    }

