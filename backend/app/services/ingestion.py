"""将 NewsAPI 条目写入 articles 表。"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.article import Article


def _parse_published_at(value: str | None) -> datetime | None:
    if not value:
        return None
    # NewsAPI: "2026-03-28T12:00:00Z"
    try:
        if value.endswith("Z"):
            value = value[:-1] + "+00:00"
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if dt.tzinfo:
            dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
        return dt
    except ValueError:
        return None


def _article_body(item: dict[str, Any]) -> str:
    content = (item.get("content") or "").strip()
    if content:
        return content
    return (item.get("description") or "").strip()


def upsert_articles_from_newsapi(db: Session, payload: dict[str, Any]) -> tuple[int, int]:
    """返回 (新增条数, 更新已存在条数)。"""
    articles = payload.get("articles") or []
    inserted = 0
    updated = 0
    now = datetime.now(timezone.utc).replace(tzinfo=None)

    for item in articles:
        url = (item.get("url") or "").strip()
        if not url or url == "https://removed.com":
            continue

        title = (item.get("title") or "(no title)").strip()
        body = _article_body(item)
        src = item.get("source") or {}
        source_name = (src.get("name") if isinstance(src, dict) else None) or "unknown"

        raw_meta: dict[str, Any] = {
            "newsapi": {
                "author": item.get("author"),
                "urlToImage": item.get("urlToImage"),
                "description": item.get("description"),
            }
        }
        raw_meta_str = json.dumps(raw_meta, ensure_ascii=False)

        existing = db.execute(select(Article).where(Article.url == url)).scalar_one_or_none()
        if existing:
            existing.title = title
            existing.content = body or existing.content
            existing.source = source_name[:128]
            existing.published_at = _parse_published_at(item.get("publishedAt")) or existing.published_at
            existing.ingested_at = now
            existing.raw_meta = raw_meta_str
            updated += 1
        else:
            db.add(
                Article(
                    url=url[:2048],
                    title=title,
                    content=body,
                    source=source_name[:128],
                    published_at=_parse_published_at(item.get("publishedAt")),
                    lang="en",
                    ingested_at=now,
                    raw_meta=raw_meta_str,
                )
            )
            inserted += 1

    db.commit()
    return inserted, updated
