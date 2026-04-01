from __future__ import annotations

import json
import re
from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.article import Article
from app.models.extraction import Extraction
from app.models.media_trust import MediaTrust
from app.models.score import Score


HYPE_WORDS = [
    "collapse",
    "crisis",
    "shocking",
    "outrage",
    "massive",
    "dead",
    "war",
    "terror",
    "surge",
    "surprised",
    "catastrophe",
]


def _bucket_from_score(fake_score: float) -> str:
    if 0.0 <= fake_score < 0.3:
        return "trusted"
    if 0.3 <= fake_score < 0.6:
        return "suspicious"
    return "high_risk"


def _semantic_hype_score(text: str) -> float:
    t = (text or "").lower()
    for w in HYPE_WORDS:
        if w in t:
            return 0.7
    return 0.4


def _normalize_source_key(source: str) -> str:
    s = (source or "").lower()
    # 一点点“别名映射”，够用演示
    if "reuters" in s:
        return "reuters"
    if "associated press" in s or re.search(r"\bap\b", s):
        return "ap"
    if "bbc" in s:
        return "bbc"
    if "cnn" in s:
        return "cnn"
    return "unknown"


def _get_trust_score(db: Session, article: Article) -> float:
    key = _normalize_source_key(article.source)
    row = db.execute(select(MediaTrust).where(MediaTrust.source_key == key)).scalar_one_or_none()
    if not row:
        return 0.45
    return float(row.trust_score)


def _compute_consistency_risk(db: Session, article: Article) -> tuple[float, float, int]:
    """
    返回： (C, consistency_risk, overlap_count)
    C 越高表示越一致，consistency_risk = 1-C
    """
    e = db.execute(select(Extraction).where(Extraction.article_id == article.id)).scalar_one_or_none()
    if not e or not e.events_json:
        return 0.0, 1.0, 0

    try:
        events = json.loads(e.events_json) if e.events_json else []
    except Exception:
        events = []

    target_locations = set()
    target_event_type = None
    if events:
        ev = events[0] or {}
        target_event_type = ev.get("event_type")
        for loc in ev.get("locations") or []:
            target_locations.add(str(loc).strip().lower())

    if not target_locations:
        # 没有地点/实体，难以做多源一致性
        return 0.0, 1.0, 0

    # 取有限数量的其他文章，避免大表慢
    others = (
        db.execute(
            select(Article)
            .where(Article.id != article.id)
            .order_by(Article.id.desc())
            .limit(50)
        )
        .scalars()
        .all()
    )

    overlap_count = 0
    for other in others:
        eo = db.execute(select(Extraction).where(Extraction.article_id == other.id)).scalar_one_or_none()
        if not eo or not eo.events_json:
            continue
        try:
            oevents = json.loads(eo.events_json) if eo.events_json else []
        except Exception:
            continue
        if not oevents:
            continue
        oev0 = oevents[0] or {}
        other_locations = set(str(x).strip().lower() for x in (oev0.get("locations") or []))
        if target_locations.intersection(other_locations):
            # 简化：地点有交集则认为同事件候选
            overlap_count += 1

    # 经验归一化：期望独立源数 3
    C = min(1.0, overlap_count / 3.0)
    consistency_risk = 1.0 - C
    return C, consistency_risk, overlap_count


def score_article(db: Session, article: Article) -> dict[str, Any]:
    """
    生成并写入 scores 表。
    采用 architecture.md 默认权重：α=0.25, β=0.45, γ=0.30
    """
    alpha = 0.25
    beta = 0.45
    gamma = 0.30

    T = _get_trust_score(db, article)
    source_risk = 1.0 - T

    C, consistency_risk, overlap_count = _compute_consistency_risk(db, article)

    # 语义误导指数：mock 下用关键词启发式
    text = f"{article.title}\n{article.content}"
    S = _semantic_hype_score(text)

    fake_score = alpha * source_risk + beta * consistency_risk + gamma * S
    fake_score = max(0.0, min(1.0, fake_score))
    bucket = _bucket_from_score(fake_score)

    # 为避免 SQL Server + ODBC 在部分环境下对中文字符串的显示编码问题，
    # MVP 阶段 reasons 先用英文（数值与含义不变，答辩更稳）。
    reasons = [
        f"Media trust T={T:.2f} (source_risk={source_risk:.2f})",
        f"Cross-source consistency C={C:.2f} (location-overlap={overlap_count}, consistency_risk={consistency_risk:.2f})",
        f"Semantic hype S={S:.2f} (heuristic from title/content keywords)",
    ]
    components = {
        "source_risk": round(source_risk, 4),
        "consistency_risk": round(consistency_risk, 4),
        "semantic_hype": round(S, 4),
    }

    reasons_json = json.dumps(reasons, ensure_ascii=False)
    components_json = json.dumps(components, ensure_ascii=False)

    now = datetime.utcnow()
    existing = db.execute(select(Score).where(Score.article_id == article.id)).scalar_one_or_none()
    if existing:
        existing.fake_score = fake_score
        existing.bucket = bucket
        existing.reasons_json = reasons_json
        existing.components_json = components_json
        existing.updated_at = now
    else:
        db.add(
            Score(
                article_id=article.id,
                fake_score=fake_score,
                bucket=bucket,
                reasons_json=reasons_json,
                components_json=components_json,
                created_at=now,
                updated_at=now,
            )
        )
    db.commit()

    return {
        "article_id": article.id,
        "fake_score": fake_score,
        "bucket": bucket,
        "reasons": reasons,
        "components": components,
        "weights": {"alpha": alpha, "beta": beta, "gamma": gamma},
    }

