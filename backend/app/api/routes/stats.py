from __future__ import annotations

import json
from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.article import Article
from app.models.extraction import Extraction
from app.models.score import Score

router = APIRouter(prefix="/api/stats", tags=["stats"])


# MVP：用抽取出来的“地点候选”映射到国家/地区代码（前端地图使用 ISO-like codes）。
# 如果你之后接入更细粒度的地理实体，只需要替换映射表与抽取字段即可。
LOCATION_TO_COUNTRY = {
    # Mainland China
    "beijing": "CN",
    "shanghai": "CN",
    "xinjiang": "CN",
    "tibet": "CN",
    "guangzhou": "CN",
    "shenzhen": "CN",
    "chongqing": "CN",
    "wuhan": "CN",
    "sichuan": "CN",
    "hubei": "CN",
    "guangdong": "CN",
    # Special regions
    "hong kong": "HK",
    "macau": "MO",
    "taiwan": "TW",
}


def _bucket_init() -> dict[str, int]:
    return {"trusted": 0, "suspicious": 0, "high_risk": 0, "total": 0}


def _normalize_loc(loc: str) -> str:
    return (loc or "").strip().lower()


@router.get("/map")
def map_stats(
    risk: str | None = None,
    from_date: datetime | None = Query(default=None, alias="from"),
    to_date: datetime | None = None,
    q: str | None = None,
    db: Session = Depends(get_db),
):
    """
    聚合舆情地图数据（MVP）：
    - 取有限候选文章，解析 `extractions.events_json` 的 locations
    - 根据 score.bucket 计数到 country
    """
    risk_map = {
        None: None,
        "trusted": "trusted",
        "suspicious": "suspicious",
        "high": "high_risk",
        "high_risk": "high_risk",
    }
    risk_bucket = risk_map.get((risk or "").lower().strip(), None) if risk else None

    # 取候选：避免 SQL Server + 解析 JSON 组合过慢
    sort_key = func.coalesce(Article.published_at, Article.ingested_at)
    base = (
        select(Article.id, Extraction.events_json, Score.bucket)
        .select_from(Article)
        .join(Extraction, Extraction.article_id == Article.id, isouter=True)
        .join(Score, Score.article_id == Article.id, isouter=True)
    )

    if from_date:
        base = base.where(sort_key >= from_date)
    if to_date:
        base = base.where(sort_key <= to_date)
    if q:
        qn = q.strip().lower()
        if qn:
            base = base.where(
                func.lower(Article.title).like(f"%{qn}%")
                | func.lower(Article.content).like(f"%{qn}%")
                | func.lower(Article.source).like(f"%{qn}%")
            )

    # 若指定 risk，就只取匹配 bucket 的文章（避免统计时多余开销）
    if risk_bucket:
        base = base.where(Score.bucket == risk_bucket)

    # 只取最近 200 条（MVP）
    rows = (
        db.execute(base.order_by(sort_key.desc(), Article.id.desc()).limit(200)).all()
    )

    countries: dict[str, dict[str, int]] = {}
    total_scored = 0

    for _, events_json, bucket in rows:
        if not bucket:
            continue
        total_scored += 1
        # 解析 extraction events
        locs: list[str] = []
        if events_json:
            try:
                evs = json.loads(events_json) if events_json else []
                ev0 = evs[0] if evs else {}
                locs = ev0.get("locations") or []
            except Exception:
                locs = []

        # 如果没有 location，就跳过（地图没有落点）
        # （为了前端“至少有东西可画”，我们后面在 total==0 时返回一个小的 mock 轮廓）
        for loc in locs:
            cn = LOCATION_TO_COUNTRY.get(_normalize_loc(loc))
            if not cn:
                continue
            if cn not in countries:
                countries[cn] = _bucket_init()
            countries[cn]["total"] += 1
            if bucket in countries[cn]:
                countries[cn][bucket] += 1

    # 前端图表需要一个稳定轮廓：即使没有 locations 也要返回一些默认节点
    if total_scored == 0 or not countries:
        countries = {
            "CN": _bucket_init(),
            "HK": _bucket_init(),
            "MO": _bucket_init(),
            "TW": _bucket_init(),
        }

    # 让 high_risk/suspicious/trusted 的计数始终是整数
    items = []
    for code, v in countries.items():
        items.append(
            {
                "country": code,
                "trusted": int(v["trusted"]),
                "suspicious": int(v["suspicious"]),
                "high_risk": int(v["high_risk"]),
                "total": int(v["total"]),
            }
        )

    # 排序：total 降序
    items.sort(key=lambda x: x["total"], reverse=True)
    return {"items": items, "updated_at": datetime.utcnow().isoformat() + "Z"}

