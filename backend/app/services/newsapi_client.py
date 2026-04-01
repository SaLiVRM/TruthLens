"""NewsAPI.org 客户端（Developer 档：注意每日次数与延迟限制）。"""

from typing import Any

import httpx

from app.config import get_settings


async def fetch_everything(
    *,
    q: str,
    page_size: int = 20,
    page: int = 1,
    language: str = "en",
) -> dict[str, Any]:
    settings = get_settings()
    if not settings.news_api_key:
        raise ValueError("未配置 NEWS_API_KEY，请在 backend/.env 中填写")

    params = {
        "q": q,
        "pageSize": min(page_size, 100),
        "page": page,
        "language": language,
        "sortBy": "publishedAt",
        "apiKey": settings.news_api_key,
    }
    url = f"{settings.newsapi_base.rstrip('/')}/everything"
    async with httpx.AsyncClient(timeout=30.0) as client:
        r = await client.get(url, params=params)
        r.raise_for_status()
        data = r.json()

    if data.get("status") != "ok":
        msg = data.get("message") or data.get("code") or str(data)
        raise RuntimeError(f"NewsAPI 返回非 ok: {msg}")

    return data
