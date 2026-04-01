from __future__ import annotations

import os
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

import httpx

from app.config import get_settings
from app.database import get_db
from app.models.edge_node import EdgeNodeStatus

router = APIRouter(prefix="/api/edge", tags=["edge"])


class HeartbeatBody(BaseModel):
    node_id: str = Field(..., max_length=64)
    alerts_increment: int = 0
    processed_increment: int = 0


@router.post("/heartbeat")
def edge_heartbeat(
    body: HeartbeatBody,
    db: Session = Depends(get_db),
    x_edge_secret: str | None = Header(default=None, alias="X-Edge-Secret"),
):
    settings = get_settings()
    if settings.edge_shared_secret:
        if not x_edge_secret or x_edge_secret != settings.edge_shared_secret:
            raise HTTPException(status_code=403, detail="X-Edge-Secret 校验失败")

    now = datetime.utcnow()
    today = now.date()
    row = db.get(EdgeNodeStatus, body.node_id.strip())
    if row:
        if row.day != today:
            row.day = today
            row.alerts_today = 0
            row.processed_today = 0
        row.last_seen = now
        row.alerts_today += max(0, body.alerts_increment)
        row.processed_today += max(0, body.processed_increment)
    else:
        db.add(
            EdgeNodeStatus(
                node_id=body.node_id.strip(),
                last_seen=now,
                day=today,
                alerts_today=max(0, body.alerts_increment),
                processed_today=max(0, body.processed_increment),
            )
        )
    db.commit()
    return {"ok": True, "updated_at": now.isoformat() + "Z"}


@router.get("/status")
def edge_status(db: Session = Depends(get_db)) -> dict[str, Any]:
    rows = db.execute(select(EdgeNodeStatus)).scalars().all()
    now = datetime.utcnow()
    items = []
    for r in rows:
        online = (now - r.last_seen).total_seconds() < 600
        items.append(
            {
                "node_id": r.node_id,
                "online": online,
                "last_seen": r.last_seen.isoformat() if r.last_seen else None,
                "alerts_today": r.alerts_today,
                "processed_today": r.processed_today,
                "day": str(r.day) if r.day else None,
            }
        )
    return {"items": items, "updated_at": now.isoformat() + "Z"}


@router.post("/alerts")
async def edge_alerts(
    payload: dict,
    db: Session = Depends(get_db),  # 预留：未来可把告警落库
    x_edge_secret: str | None = Header(default=None, alias="X-Edge-Secret"),
):
    """
    边缘侧告警上报（MVP）：
    - 校验 X-Edge-Secret（若后端配置了 edge_shared_secret）
    - 若配置了 DINGTALK_WEBHOOK_URL，就转发到钉钉机器人
    - 没配置则只返回 ok=false
    """
    settings = get_settings()

    # optional secret check
    if settings.edge_shared_secret:
        if not x_edge_secret or x_edge_secret != settings.edge_shared_secret:
            raise HTTPException(status_code=403, detail="X-Edge-Secret 校验失败")

    webhook = settings.dingtalk_webhook_url or os.getenv("DINGTALK_WEBHOOK_URL", "")
    if not webhook:
        return {
            "ok": False,
            "reason": "缺少 DINGTALK_WEBHOOK_URL（MVP：未配置，告警仅返回）",
            "received": payload,
            "updated_at": datetime.utcnow().isoformat() + "Z",
        }

    # 组装钉钉消息（尽量兼容不同 payload 形态）
    bucket = payload.get("bucket") or payload.get("risk") or ""
    article_id = payload.get("article_id")
    title = payload.get("title") or ""
    url = payload.get("url") or ""
    score = payload.get("fake_score") or payload.get("score")
    reasons = payload.get("reasons")
    if isinstance(reasons, list):
        reasons = "; ".join(str(x) for x in reasons[:5])
    reasons = reasons or ""

    msg = payload.get("message") or payload.get("text") or ""
    if not msg:
        lines = ["TruthLens 高风险预警", f"标题：{title}" if title else None, f"风险等级：{bucket}", f"FakeScore：{score}"]
        if reasons:
            lines.append(f"原因：{reasons}")
        lines.append(f"链接：{url}" if url else None)
        lines.append(f"article_id：{article_id}")
        msg = "\n".join(x for x in lines if x)

    dt_payload = {"msgtype": "text", "text": {"content": msg}}

    async with httpx.AsyncClient(timeout=20.0) as client:
        r = await client.post(webhook, json=dt_payload)
        r.raise_for_status()

    return {"ok": True, "forwarded": True, "updated_at": datetime.utcnow().isoformat() + "Z"}

