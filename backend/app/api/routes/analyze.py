from __future__ import annotations

import json
import re
from datetime import datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user_optional
from app.database import get_db
from app.models.article import Article
from app.models.extraction import Extraction
from app.models.user_models import AnalysisHistory, User
from app.services.article_input_service import ensure_article_from_text, ensure_article_from_url
from app.services.extraction_service import extract_and_upsert
from app.services.related_service import fetch_related_articles
from app.services.scoring_service import score_article

router = APIRouter(prefix="/api", tags=["analyze"])


class AnalyzeRequest(BaseModel):
    url: str | None = None
    text: str | None = None

    model_config = {"extra": "ignore"}


def _build_summary(article: Article, events: list[dict[str, Any]]) -> str:
    if events:
        ev0 = events[0] or {}
        claims = ev0.get("claims") or []
        if claims:
            return " ".join(str(c) for c in claims[:3])
    body = (article.content or "").strip()
    if not body:
        return article.title
    one_line = re.sub(r"\s+", " ", body)[:400]
    return one_line + ("…" if len(body) > 400 else "")


def _semantic_panel(components: dict[str, Any]) -> dict[str, Any]:
    S = float(components.get("semantic_hype") or 0.5)
    hype_level = "high" if S >= 0.65 else ("medium" if S >= 0.5 else "low")
    return {
        "sentiment": "neutral",
        "exaggeration": hype_level,
        "inflammatory_language": "elevated" if S >= 0.65 else "low",
        "semantic_hype_score": round(S, 4),
    }


@router.post("/analyze")
def analyze_article(
    req: AnalyzeRequest,
    user: Annotated[User | None, Depends(get_current_user_optional)],
    db: Session = Depends(get_db),
):
    """
    主动分析：URL 或文本 → 入库 → 抽取 → 评分 → 返回 guidance 结构。
    fake_score 使用 0–100 整数；risk_level 同 bucket。
    """
    has_url = bool((req.url or "").strip())
    has_text = bool((req.text or "").strip())
    if not has_url and not has_text:
        raise HTTPException(status_code=400, detail="至少需要提供 url 或 text 之一")
    if has_url and has_text:
        raise HTTPException(status_code=400, detail="请只提供 url 或 text 其中之一")

    try:
        if has_url:
            article = ensure_article_from_url(db, req.url or "")
        else:
            article = ensure_article_from_text(db, req.text or "")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"获取或创建文章失败: {e}") from e

    extract_and_upsert(db, article)
    db.refresh(article)
    score_out = score_article(db, article)

    events: list[dict[str, Any]] = []
    e = db.execute(select(Extraction).where(Extraction.article_id == article.id)).scalar_one_or_none()
    if e and e.events_json:
        try:
            events = json.loads(e.events_json) if e.events_json else []
        except Exception:
            events = []

    summary = _build_summary(article, events)
    related_raw = fetch_related_articles(db, article.id, top_k=5)
    related = [
        {
            "id": r["id"],
            "url": r["url"],
            "title": r["title"],
            "source": r["source"],
            "fake_score": round(float(r["fake_score"]) * 100, 1) if r.get("fake_score") is not None else None,
            "risk_level": r.get("bucket"),
        }
        for r in related_raw
    ]

    fs = float(score_out["fake_score"])
    fake_score_100 = int(round(min(100, max(0, fs * 100))))

    out: dict[str, Any] = {
        "article_id": article.id,
        "summary": summary,
        "fake_score": fake_score_100,
        "risk_level": score_out["bucket"],
        "reasons": score_out["reasons"],
        "events": events,
        "related": related,
        "semantic": _semantic_panel(score_out.get("components") or {}),
        "url": article.url,
        "title": article.title,
    }

    if user:
        inp = ((req.url or req.text or "") or "").strip()[:12000]
        db.add(
            AnalysisHistory(
                user_id=user.id,
                input_text=inp or None,
                result_json=json.dumps(out, ensure_ascii=False),
                created_at=datetime.utcnow(),
            )
        )
        db.commit()

    return out
