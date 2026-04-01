from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import Date, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class EdgeNodeStatus(Base):
    """边缘节点心跳与当日计数（大屏联动）。"""

    __tablename__ = "edge_node_status"

    node_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    last_seen: Mapped[datetime] = mapped_column(DateTime(timezone=False), nullable=False)
    day: Mapped[date] = mapped_column(Date, nullable=False)
    alerts_today: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    processed_today: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
