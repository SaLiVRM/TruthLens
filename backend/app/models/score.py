from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import BigInteger, DECIMAL, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Score(Base):
    __tablename__ = "scores"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    article_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True)

    fake_score: Mapped[float] = mapped_column(DECIMAL(6, 5), nullable=False)
    bucket: Mapped[str] = mapped_column(String(16), nullable=False)

    # SQL Server：直接存 JSON 字符串
    reasons_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    components_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(nullable=False, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(nullable=False, default=datetime.utcnow)

