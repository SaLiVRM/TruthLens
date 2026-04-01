"""相关新闻检索（从 articles 路由抽离，供 analyze 等复用）。"""

from __future__ import annotations

import json
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.article import Article
from app.models.extraction import Extraction
from app.models.score import Score


def fetch_related_articles(db: Session, article_id: int, top_k: int = 5) -> list[dict[str, Any]]:
    a = db.get(Article, article_id)
    if not a:
        return []

    e0 = db.execute(select(Extraction).where(Extraction.article_id == article_id)).scalar_one_or_none()
    target_event_type = None
    target_locations: set[str] = set()
    if e0 and e0.events_json:
        try:
            events0 = json.loads(e0.events_json) if e0.events_json else []
            ev0 = events0[0] if events0 else {}
            target_event_type = ev0.get("event_type")
            for loc in ev0.get("locations") or []:
                target_locations.add(str(loc).strip().lower())
        except Exception:
            pass

    candidates = db.execute(
        select(Article.id, Article.url, Article.title, Article.source, Article.published_at, Extraction.events_json)
        .join(Extraction, Extraction.article_id == Article.id, isouter=True)
        .where(Article.id != article_id)
        .order_by(Article.id.desc())
        .limit(80)
    ).all()

    scored: list[dict[str, Any]] = []
    for cid, url, title, source, published_at, events_json in candidates:
        if not events_json:
            continue
        try:
            evs = json.loads(events_json) if events_json else []
        except Exception:
            continue
        ev = evs[0] if evs else {}
        other_type = ev.get("event_type")
        other_locations = set(str(x).strip().lower() for x in (ev.get("locations") or []))
        overlap = len(target_locations.intersection(other_locations)) if target_locations else 0
        type_match = 1.0 if (target_event_type and other_type == target_event_type) else 0.0

        location_component = min(1.0, overlap / 3.0)
        sim = 0.6 * location_component + 0.4 * type_match
        if sim <= 0 and (not target_event_type and not target_locations):
            continue

        matched_locations = sorted({x for x in other_locations if x in target_locations}) if target_locations else []
        scored.append(
            {
                "id": cid,
                "url": url,
                "title": title,
                "source": source,
                "published_at": published_at.isoformat() if published_at else None,
                "similarity": sim,
                "matched_event_type": bool(type_match),
                "matched_locations": matched_locations[:6],
                "location_overlap": overlap,
            }
        )

    scored.sort(key=lambda x: x["similarity"], reverse=True)
    scored = scored[: max(1, min(int(top_k), 10))]
    ids = [x["id"] for x in scored]

    if not ids:
        return []

    scores_map: dict[int, Score] = {
        s.article_id: s
        for s in db.execute(select(Score).where(Score.article_id.in_(ids))).scalars().all()
    }

    for it in scored:
        s = scores_map.get(it["id"])
        it["bucket"] = s.bucket if s else None
        it["fake_score"] = float(s.fake_score) if s else None

    return scored
