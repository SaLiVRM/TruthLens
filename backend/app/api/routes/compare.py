from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.article import Article
from app.models.extraction import Extraction
from app.models.score import Score
from app.services.article_input_service import ensure_article_from_text, ensure_article_from_url
from app.services.extraction_service import extract_and_upsert
from app.services.scoring_service import score_article

router = APIRouter(tags=["compare"])


def _compare_payload(db: Session, id_list: list[int]) -> dict[str, Any]:
    articles = db.execute(select(Article).where(Article.id.in_(id_list))).scalars().all()
    if not articles:
        raise HTTPException(status_code=404, detail="未找到对应文章")

    extractions = {
        e.article_id: e
        for e in db.execute(select(Extraction).where(Extraction.article_id.in_(id_list))).scalars().all()
        if e
    }
    scores = {
        s.article_id: s
        for s in db.execute(select(Score).where(Score.article_id.in_(id_list))).scalars().all()
        if s
    }

    items: list[dict[str, Any]] = []
    for a in articles:
        e = extractions.get(a.id)
        s = scores.get(a.id)

        events: list[dict[str, Any]] = []
        model_name: str | None = None
        if e:
            model_name = e.model
            try:
                events = json.loads(e.events_json) if e.events_json else []
            except Exception:
                events = []

        score_out: dict[str, Any] | None = None
        if s:
            reasons: list[str] = []
            components: dict[str, Any] = {}
            if s.reasons_json:
                try:
                    reasons = json.loads(s.reasons_json)
                except Exception:
                    reasons = [str(s.reasons_json)]
            if s.components_json:
                try:
                    components = json.loads(s.components_json)
                except Exception:
                    components = {"raw": s.components_json}

            score_out = {
                "fake_score": float(s.fake_score),
                "bucket": s.bucket,
                "reasons": reasons,
                "components": components,
                "updated_at": s.updated_at.isoformat() if s.updated_at else None,
            }

        items.append(
            {
                "id": a.id,
                "url": a.url,
                "title": a.title,
                "source": a.source,
                "published_at": a.published_at.isoformat() if a.published_at else None,
                "extraction": {"model": model_name, "events": events},
                "score": score_out,
            }
        )

    same_event, differences, conflicts = _multi_source_hints(items)

    ranked = sorted(
        items,
        key=lambda it: (it.get("score") or {}).get("fake_score") or 0.0,
        reverse=True,
    )
    ranking = []
    for it in ranked:
        fs = float((it.get("score") or {}).get("fake_score") or 0.0)
        ranking.append(
            {
                "article_id": it["id"],
                "title": it["title"],
                "fake_score": int(round(min(100, max(0, fs * 100)))),
                "risk_level": (it.get("score") or {}).get("bucket"),
            }
        )

    return {
        "ids": id_list,
        "items": items,
        "same_event": same_event,
        "differences": differences,
        "conflicts": conflicts,
        "ranking": ranking,
        "updated_at": datetime.utcnow().isoformat() + "Z",
    }


def _multi_source_hints(items: list[dict[str, Any]]) -> tuple[bool, list[str], list[str]]:
    """基于抽取事件的极简多源提示。"""
    differences: list[str] = []
    conflicts: list[str] = []
    types: set[str] = set()
    all_locs: list[set[str]] = []

    for it in items:
        evs = (it.get("extraction") or {}).get("events") or []
        ev0 = evs[0] if evs else {}
        et = ev0.get("event_type") or "unknown"
        types.add(str(et))
        locs = set(str(x).strip().lower() for x in (ev0.get("locations") or []))
        all_locs.append(locs)

    titles = [it.get("title") or "" for it in items]
    sources = [it.get("source") or "" for it in items]
    if len(set(titles)) > 1:
        differences.append("Titles differ across sources.")
    if len(set(sources)) > 1:
        differences.append("Reporting sources differ (may affect framing).")

    same_event = len(types) <= 1 or (len(types) == 2 and "unknown" in types)
    if all_locs:
        inter = set.intersection(*[x for x in all_locs if x]) if any(all_locs) else set()
        if inter:
            same_event = True
        elif len(items) > 1 and all(all_locs):
            same_event = False
            conflicts.append("Location entities do not overlap; may describe different events.")

    return same_event, differences, conflicts


def _item_string_to_article(db: Session, item: str) -> Article:
    s = (item or "").strip()
    if not s:
        raise HTTPException(status_code=400, detail="items 中存在空项")
    low = s.lower()
    if low.startswith("http://") or low.startswith("https://"):
        try:
            return ensure_article_from_url(db, s)
        except Exception as e:
            raise HTTPException(status_code=502, detail=f"无法拉取 URL: {e}") from e
    try:
        return ensure_article_from_text(db, s)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


class ComparePostBody(BaseModel):
    items: list[str] = Field(..., min_length=2, max_length=15)


@router.get("/api/compare")
def compare(
    ids: str = Query(..., description="逗号分隔的 article_id，如 1,2,3"),
    db: Session = Depends(get_db),
):
    raw = ids.strip()
    if not raw:
        raise HTTPException(status_code=400, detail="ids 不能为空")

    try:
        id_list = [int(x) for x in raw.split(",") if x.strip()]
    except Exception:
        raise HTTPException(status_code=400, detail="ids 格式错误，应为逗号分隔整数")

    id_list = sorted(set(id_list))
    if not id_list:
        raise HTTPException(status_code=400, detail="ids 不能为空")
    if len(id_list) > 15:
        raise HTTPException(status_code=400, detail="最多比较 15 篇文章")

    return _compare_payload(db, id_list)


@router.post("/api/compare")
def compare_post(body: ComparePostBody, db: Session = Depends(get_db)):
    """
    多源对比：每项为 URL 或一段文本；自动入库、抽取、评分后返回合并分析。
    """
    seen_ids: list[int] = []
    for item in body.items:
        a = _item_string_to_article(db, item)
        extract_and_upsert(db, a)
        score_article(db, a)
        db.refresh(a)
        seen_ids.append(a.id)

    id_list = sorted(set(seen_ids))
    if len(id_list) < 2:
        raise HTTPException(status_code=400, detail="解析后至少需要 2 篇不同文章")

    return _compare_payload(db, id_list)
