from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.services.ingestion import upsert_articles_from_newsapi
from app.services.newsapi_client import fetch_everything

router = APIRouter(prefix="/api/ingest", tags=["ingest"])


@router.post("/newsapi")
async def ingest_newsapi(
    q: str | None = None,
    page_size: int = 20,
    page: int = 1,
    language: str = "en",
    db: Session = Depends(get_db),
):
    """
    从 NewsAPI 拉取一页写入数据库。
    Developer 档：注意每日请求上限，不要频繁点击。
    """
    settings = get_settings()
    query = (q or settings.default_news_query or "China").strip()
    if not query:
        raise HTTPException(status_code=400, detail="q 不能为空")

    try:
        payload = await fetch_everything(q=query, page_size=page_size, page=page, language=language)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"NewsAPI 请求失败: {e}") from e

    inserted, updated = upsert_articles_from_newsapi(db, payload)
    return {
        "query": query,
        "total_results": payload.get("totalResults"),
        "batch_size": len(payload.get("articles") or []),
        "inserted": inserted,
        "updated": updated,
    }
