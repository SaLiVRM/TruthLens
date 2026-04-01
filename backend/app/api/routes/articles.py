from fastapi import APIRouter, Depends, HTTPException, Query
import json
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from datetime import datetime
from typing import Any

from app.database import get_db
from app.models.article import Article
from app.models.extraction import Extraction
from app.models.score import Score
from app.services.extraction_service import extract_and_upsert
from app.services.related_service import fetch_related_articles
from app.services.scoring_service import score_article

router = APIRouter(prefix="/api/articles", tags=["articles"])


def _image_url_from_article(a: Article) -> str | None:
    if not a.raw_meta:
        return None
    try:
        meta = json.loads(a.raw_meta) if isinstance(a.raw_meta, str) else a.raw_meta
        if isinstance(meta, dict):
            n = meta.get("newsapi")
            if isinstance(n, dict) and n.get("urlToImage"):
                return str(n["urlToImage"])[:2048]
    except Exception:
        return None
    return None


@router.get("")
def list_articles(
    page: int = 1,
    page_size: int = 20,
    risk: str | None = None,
    from_date: datetime | None = Query(default=None, alias="from"),
    to_date: datetime | None = None,
    q: str | None = None,
    db: Session = Depends(get_db),
):
    page = max(page, 1)
    page_size = min(max(page_size, 1), 100)

    risk_map = {
        "trusted": "trusted",
        "suspicious": "suspicious",
        "high": "high_risk",
        "high_risk": "high_risk",
    }
    risk_bucket = risk_map.get((risk or "").lower().strip(), None) if risk else None

    # SQL Server 不支持 ORDER BY ... NULLS LAST，因此用 COALESCE 保证可排序性。
    # 逻辑：published_at 优先；published_at 为空则用 ingested_at。
    sort_key = func.coalesce(Article.published_at, Article.ingested_at)

    base = (
        select(Article, Score.fake_score, Score.bucket)
        .select_from(Article)
        .outerjoin(Score, Score.article_id == Article.id)
    )

    if from_date:
        base = base.where(sort_key >= from_date)
    if to_date:
        base = base.where(sort_key <= to_date)
    if risk_bucket:
        base = base.where(Score.bucket == risk_bucket)
    if q:
        qn = q.strip().lower()
        if qn:
            base = base.where(
                func.lower(Article.title).like(f"%{qn}%")
                | func.lower(Article.content).like(f"%{qn}%")
                | func.lower(Article.url).like(f"%{qn}%")
                | func.lower(Article.source).like(f"%{qn}%")
            )

    total_stmt = (
        select(func.count(func.distinct(Article.id)))
        .select_from(base.subquery())
    )

    stmt = base.order_by(sort_key.desc(), Article.id.desc())
    page_stmt = stmt.offset((page - 1) * page_size).limit(page_size)
    total = db.execute(total_stmt).scalar_one()
    rows = db.execute(page_stmt).all()

    return {
        "page": page,
        "page_size": page_size,
        "total": total,
        "items": [
            {
                "id": a.id,
                "url": a.url,
                "title": a.title,
                "source": a.source,
                "published_at": a.published_at.isoformat() if a.published_at else None,
                "ingested_at": a.ingested_at.isoformat() if a.ingested_at else None,
                "preview": a.content[:240] + ("…" if len(a.content) > 240 else ""),
                "fake_score": float(fake_score) if fake_score is not None else None,
                "bucket": bucket,
                "image_url": _image_url_from_article(a),
            }
            for (a, fake_score, bucket) in rows
        ],
    }


@router.get("/{article_id:int}")
def get_article(article_id: int, db: Session = Depends(get_db)):
    a = db.get(Article, article_id)
    if not a:
        raise HTTPException(status_code=404, detail="文章不存在")

    raw_meta = a.raw_meta
    if isinstance(raw_meta, str):
        try:
            raw_meta = json.loads(raw_meta)
        except Exception:
            # 防御：即使 JSON 存储异常也不影响页面展示
            pass

    # latest extraction
    e = db.execute(select(Extraction).where(Extraction.article_id == article_id)).scalar_one_or_none()
    events: list[dict[str, Any]] = []
    model_name: str | None = None
    if e:
        model_name = e.model
        try:
            events = json.loads(e.events_json) if e.events_json else []
        except Exception:
            events = []

    # latest score
    s = db.execute(select(Score).where(Score.article_id == article_id)).scalar_one_or_none()
    score_out: dict[str, Any] | None = None
    if s:
        reasons = []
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

    return {  # noqa: C408
        "id": a.id,
        "url": a.url,
        "title": a.title,
        "content": a.content,
        "source": a.source,
        "published_at": a.published_at.isoformat() if a.published_at else None,
        "ingested_at": a.ingested_at.isoformat() if a.ingested_at else None,
        "lang": a.lang,
        "raw_meta": raw_meta,
        "extraction": {"model": model_name, "events": events},
        "score": score_out,
    }


@router.get("/{article_id:int}/content")
def get_article_content(article_id: int, db: Session = Depends(get_db)):
    a = db.get(Article, article_id)
    if not a:
        raise HTTPException(status_code=404, detail="文章不存在")
    return {
        "id": a.id,
        "url": a.url,
        "title": a.title,
        "content": a.content,
        "source": a.source,
        "published_at": a.published_at.isoformat() if a.published_at else None,
    }


@router.post("/{article_id:int}/extract")
def extract_article(article_id: int, db: Session = Depends(get_db)):
    a = db.get(Article, article_id)
    if not a:
        raise HTTPException(status_code=404, detail="文章不存在")

    updated, model_name = extract_and_upsert(db, a)
    return {"article_id": article_id, "updated": updated, "model": model_name}


@router.post("/{article_id:int}/reanalyze")
def reanalyze_article(article_id: int, db: Session = Depends(get_db)):
    """
    语义重算（MVP 别名）。
    - 当前实现直接复用 extract_and_upsert：如果已有 extraction，会覆盖更新。
    """
    a = db.get(Article, article_id)
    if not a:
        raise HTTPException(status_code=404, detail="文章不存在")

    updated, model_name = extract_and_upsert(db, a)
    return {"article_id": article_id, "updated": updated, "model": model_name}


@router.get("/{article_id:int}/extractions")
def get_extractions(article_id: int, db: Session = Depends(get_db)):
    a = db.get(Article, article_id)
    if not a:
        raise HTTPException(status_code=404, detail="文章不存在")

    e = db.execute(select(Extraction).where(Extraction.article_id == article_id)).scalar_one_or_none()
    if not e:
        return {"article_id": article_id, "model": None, "events": []}

    try:
        events = json.loads(e.events_json) if e.events_json else []
    except Exception:
        events = []

    return {"article_id": article_id, "model": e.model, "events": events}


@router.get("/{article_id:int}/related")
def related_articles(article_id: int, db: Session = Depends(get_db), top_k: int = 5):
    """
    MVP：用 extraction 的 first event_type + locations 做一个“相似事件”近邻搜索。
    - SQL Server 不做复杂 JSON 检索：先取有限候选（按 article.id 倒序），再在 Python 里解析 events。
    """
    a = db.get(Article, article_id)
    if not a:
        raise HTTPException(status_code=404, detail="文章不存在")

    scored = fetch_related_articles(db, article_id, top_k=top_k)
    return {"article_id": article_id, "related": scored}


@router.post("/{article_id:int}/score")
def score_article_endpoint(article_id: int, db: Session = Depends(get_db)):
    a = db.get(Article, article_id)
    if not a:
        raise HTTPException(status_code=404, detail="文章不存在")

    out = score_article(db, a)
    return out


@router.get("/{article_id:int}/score")
def get_score(article_id: int, db: Session = Depends(get_db)):
    # 简化：直接跑一次读表，不做 join
    from app.models.score import Score

    s = db.execute(select(Score).where(Score.article_id == article_id)).scalar_one_or_none()
    if not s:
        return {"article_id": article_id, "score": None, "message": "尚未评分（请 POST /score 生成）"}

    reasons = []
    components = {}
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

    return {
        "article_id": article_id,
        "fake_score": float(s.fake_score),
        "bucket": s.bucket,
        "reasons": reasons,
        "components": components,
        "updated_at": s.updated_at.isoformat() if s.updated_at else None,
    }
