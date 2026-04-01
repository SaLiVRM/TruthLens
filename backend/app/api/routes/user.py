from __future__ import annotations

import json
import re
from datetime import datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database import get_db
from app.models.article import Article
from app.models.user_models import AnalysisHistory, User, UserFavorite, UserHistory
from app.services.auth_service import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/api/user", tags=["user"])


class RegisterBody(BaseModel):
    username: str = Field(..., min_length=2, max_length=64)
    password: str = Field(..., min_length=4, max_length=128)


class LoginBody(BaseModel):
    username: str
    password: str


_USERNAME_RE = re.compile(r"^[a-zA-Z0-9_\-\u4e00-\u9fff]+$")


@router.post("/register")
def register(body: RegisterBody, db: Session = Depends(get_db)):
    u = body.username.strip()
    if not _USERNAME_RE.match(u):
        raise HTTPException(status_code=400, detail="用户名仅允许字母数字下划线或中文")
    exists = db.execute(select(User).where(User.username == u)).scalar_one_or_none()
    if exists:
        raise HTTPException(status_code=400, detail="用户名已存在")
    user = User(username=u, password_hash=hash_password(body.password), created_at=datetime.utcnow())
    db.add(user)
    db.commit()
    db.refresh(user)
    token = create_access_token(str(user.id), {"username": user.username})
    return {"access_token": token, "token_type": "bearer", "user_id": user.id, "username": user.username}


@router.post("/login")
def login(body: LoginBody, db: Session = Depends(get_db)):
    u = body.username.strip()
    user = db.execute(select(User).where(User.username == u)).scalar_one_or_none()
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    token = create_access_token(str(user.id), {"username": user.username})
    return {"access_token": token, "token_type": "bearer", "user_id": user.id, "username": user.username}


@router.get("/me")
def me(user: Annotated[User, Depends(get_current_user)]):
    return {"id": user.id, "username": user.username, "created_at": user.created_at.isoformat() if user.created_at else None}


@router.get("/history")
def list_history(user: Annotated[User, Depends(get_current_user)], db: Session = Depends(get_db), limit: int = 50):
    limit = max(1, min(limit, 200))
    rows = db.execute(
        select(UserHistory, Article)
        .join(Article, Article.id == UserHistory.article_id)
        .where(UserHistory.user_id == user.id)
        .order_by(desc(UserHistory.viewed_at))
        .limit(limit)
    ).all()
    return {
        "items": [
            {
                "article_id": a.id,
                "title": a.title,
                "url": a.url,
                "source": a.source,
                "viewed_at": h.viewed_at.isoformat() if h.viewed_at else None,
            }
            for h, a in rows
        ]
    }


@router.get("/favorites")
def list_favorites(user: Annotated[User, Depends(get_current_user)], db: Session = Depends(get_db)):
    rows = db.execute(
        select(UserFavorite, Article)
        .join(Article, Article.id == UserFavorite.article_id)
        .where(UserFavorite.user_id == user.id)
        .order_by(desc(UserFavorite.created_at))
    ).all()
    return {
        "items": [
            {
                "article_id": a.id,
                "title": a.title,
                "url": a.url,
                "source": a.source,
                "favorited_at": f.created_at.isoformat() if f.created_at else None,
            }
            for f, a in rows
        ]
    }


@router.get("/analysis")
def list_analysis_history(user: Annotated[User, Depends(get_current_user)], db: Session = Depends(get_db), limit: int = 50):
    limit = max(1, min(limit, 200))
    rows = (
        db.execute(
            select(AnalysisHistory)
            .where(AnalysisHistory.user_id == user.id)
            .order_by(desc(AnalysisHistory.created_at))
            .limit(limit)
        )
        .scalars()
        .all()
    )
    items: list[dict[str, Any]] = []
    for r in rows:
        try:
            parsed = json.loads(r.result_json) if r.result_json else {}
        except Exception:
            parsed = {"raw": r.result_json}
        items.append(
            {
                "id": r.id,
                "input_text": r.input_text,
                "result": parsed,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
        )
    return {"items": items}


class ArticleIdBody(BaseModel):
    article_id: int = Field(..., ge=1)


@router.post("/history")
def record_history(
    body: ArticleIdBody,
    user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
):
    a = db.get(Article, body.article_id)
    if not a:
        raise HTTPException(status_code=404, detail="文章不存在")
    h = UserHistory(user_id=user.id, article_id=a.id, viewed_at=datetime.utcnow())
    db.add(h)
    db.commit()
    return {"ok": True}


@router.post("/favorites")
def add_favorite(
    body: ArticleIdBody,
    user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
):
    a = db.get(Article, body.article_id)
    if not a:
        raise HTTPException(status_code=404, detail="文章不存在")
    exists = db.execute(
        select(UserFavorite).where(UserFavorite.user_id == user.id, UserFavorite.article_id == a.id)
    ).scalar_one_or_none()
    if exists:
        return {"ok": True, "duplicate": True}
    db.add(UserFavorite(user_id=user.id, article_id=a.id, created_at=datetime.utcnow()))
    db.commit()
    return {"ok": True}


@router.delete("/favorites/{article_id:int}")
def remove_favorite(
    article_id: int,
    user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
):
    row = db.execute(
        select(UserFavorite).where(UserFavorite.user_id == user.id, UserFavorite.article_id == article_id)
    ).scalar_one_or_none()
    if row:
        db.delete(row)
        db.commit()
    return {"ok": True}
