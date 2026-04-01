from __future__ import annotations

import json
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database import get_db
from app.models.dashboard_config import DashboardConfig
from app.models.user_models import User
from app.services.dashboard_data_service import build_dashboard_summary

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])

DEFAULT_CONFIG: dict[str, bool] = {
    "geo": True,
    "trend": True,
    "topics": True,
    "mediaBar": True,
    "scatter": True,
    "semPie": True,
    "conHist": True,
    "words": True,
    "highList": True,
    "prop": True,
    "aiSum": True,
    "aiAdv": True,
}


@router.get("/summary")
def dashboard_summary(db: Session = Depends(get_db)):
    return build_dashboard_summary(db)


@router.get("/config")
def get_dashboard_config(
    user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
):
    row = db.execute(select(DashboardConfig).where(DashboardConfig.user_id == user.id)).scalar_one_or_none()
    if not row:
        return {"config": DEFAULT_CONFIG.copy()}
    try:
        data = json.loads(row.config_json)
        merged = {**DEFAULT_CONFIG, **{k: bool(v) for k, v in data.items() if k in DEFAULT_CONFIG}}
        return {"config": merged}
    except Exception:
        return {"config": DEFAULT_CONFIG.copy()}


class DashboardConfigBody(BaseModel):
    config: dict[str, bool] = Field(default_factory=dict)


@router.put("/config")
def put_dashboard_config(
    body: DashboardConfigBody,
    user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
):
    clean = {k: bool(v) for k, v in body.config.items() if k in DEFAULT_CONFIG}
    if not clean:
        raise HTTPException(status_code=400, detail="config 无有效键")
    merged = {**DEFAULT_CONFIG, **clean}
    row = db.execute(select(DashboardConfig).where(DashboardConfig.user_id == user.id)).scalar_one_or_none()
    now = datetime.utcnow()
    if row:
        row.config_json = json.dumps(merged, ensure_ascii=False)
        row.updated_at = now
    else:
        db.add(DashboardConfig(user_id=user.id, config_json=json.dumps(merged, ensure_ascii=False), updated_at=now))
    db.commit()
    return {"config": merged}


def public_default_config() -> dict[str, bool]:
    return DEFAULT_CONFIG.copy()
