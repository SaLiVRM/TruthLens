from __future__ import annotations

from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models.article import Article
from app.services.workflow_service import get_workflow_definition, run_article_workflow


router = APIRouter(prefix="/api/workflow", tags=["workflow"])


@router.get("/article-analysis/definition")
def workflow_definition() -> dict[str, Any]:
    """
    返回 TruthLens 文章分析工作流的静态定义。
    - 前端可用此结果绘制「类似 Dify」的节点-边示意图。
    """
    data = get_workflow_definition()
    settings = get_settings()
    return {
        "id": data["id"],
        "name": data["name"],
        "nodes": data["nodes"],
        "edges": data["edges"],
        "analysis_mode": settings.analysis_mode,
        "tongyi_workflow_url_configured": bool(settings.tongyi_workflow_url),
        "updated_at": datetime.utcnow().isoformat() + "Z",
    }


@router.post("/article-analysis/run/{article_id:int}")
def workflow_run_article(
    article_id: int,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """
    对指定 article_id 运行一次工作流，并返回执行 trace。
    - 实际抽取与评分逻辑与现有 /extract + /score 一致，只是以「工作流」视角聚合结果。
    """
    article = db.get(Article, article_id)
    if not article:
        raise HTTPException(status_code=404, detail="文章不存在")

    run_out = run_article_workflow(db, article)
    return {
        "workflow_id": run_out["workflow_id"],
        "article_id": article_id,
        "trace": run_out["trace"],
        "updated_at": datetime.utcnow().isoformat() + "Z",
    }

