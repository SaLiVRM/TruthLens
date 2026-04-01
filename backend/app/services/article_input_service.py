"""从 URL 或纯文本创建/获取 Article，供主动分析使用。"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from html import unescape
from typing import Any
from urllib.parse import urlparse

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.article import Article


def _strip_html(html: str) -> str:
    s = re.sub(r"(?is)<script[^>]*>.*?</script>", " ", html)
    s = re.sub(r"(?is)<style[^>]*>.*?</style>", " ", s)
    s = re.sub(r"(?is)<[^>]+>", " ", s)
    s = unescape(s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def fetch_url_text(url: str, timeout: float = 20.0) -> tuple[str, str]:
    """
    返回 (title_guess, plain_text)。
    title 从 <title> 简单提取，失败则为域名。
    """
    headers = {
        "User-Agent": "TruthLens/1.0 (research; +https://localhost)",
        "Accept": "text/html,application/xhtml+xml,*/*;q=0.8",
    }
    with httpx.Client(follow_redirects=True, timeout=timeout) as client:
        r = client.get(url, headers=headers)
        r.raise_for_status()
        raw = r.text

    title_m = re.search(r"(?is)<title[^>]*>([^<]+)</title>", raw)
    title = (title_m.group(1).strip() if title_m else "") or urlparse(url).netloc or "fetched"

    body = _strip_html(raw)
    if len(body) > 50000:
        body = body[:50000] + "…"
    return title, body


def ensure_article_from_url(db: Session, url: str) -> Article:
    url = (url or "").strip()
    if not url:
        raise ValueError("url 不能为空")

    normalized = url[:2048]
    existing = db.execute(select(Article).where(Article.url == normalized)).scalar_one_or_none()
    if existing:
        return existing

    title, content = fetch_url_text(normalized)
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    raw_meta: dict[str, Any] = {"fetched": {"fetched_at": now.isoformat()}}
    a = Article(
        url=normalized,
        title=title[:8000] if len(title) > 8000 else title,
        content=content or "(empty)",
        source="web_fetch",
        published_at=None,
        lang="en",
        ingested_at=now,
        raw_meta=json.dumps(raw_meta, ensure_ascii=False),
    )
    db.add(a)
    db.commit()
    db.refresh(a)
    return a


def ensure_article_from_text(db: Session, text: str) -> Article:
    text = (text or "").strip()
    if not text:
        raise ValueError("text 不能为空")

    h = hashlib.sha256(text.encode("utf-8")).hexdigest()[:20]
    synthetic_url = f"text:inline:{h}"
    existing = db.execute(select(Article).where(Article.url == synthetic_url)).scalar_one_or_none()
    if existing:
        existing.title = (text[:200] + ("…" if len(text) > 200 else "")).strip() or existing.title
        existing.content = text[:100000] if len(text) > 100000 else text
        existing.ingested_at = datetime.now(timezone.utc).replace(tzinfo=None)
        db.commit()
        db.refresh(existing)
        return existing

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    title = (text[:200] + ("…" if len(text) > 200 else "")).strip() or "User text"
    meta = {"inline": True, "created_at": now.isoformat()}
    a = Article(
        url=synthetic_url,
        title=title,
        content=text[:100000] if len(text) > 100000 else text,
        source="user_text",
        published_at=None,
        lang="zh",
        ingested_at=now,
        raw_meta=json.dumps(meta, ensure_ascii=False),
    )
    db.add(a)
    db.commit()
    db.refresh(a)
    return a
