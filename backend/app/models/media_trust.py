from __future__ import annotations

from datetime import datetime

from sqlalchemy import DECIMAL, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class MediaTrust(Base):
    __tablename__ = "media_trust"

    source_key: Mapped[str] = mapped_column(String(128), primary_key=True)
    trust_score: Mapped[float] = mapped_column(DECIMAL(5, 4), nullable=False)

    created_at: Mapped[datetime] = mapped_column(nullable=False, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(nullable=False, default=datetime.utcnow)

