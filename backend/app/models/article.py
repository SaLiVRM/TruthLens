from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import BigInteger, DateTime, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Article(Base):
    __tablename__ = "articles"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    url: Mapped[str] = mapped_column(String(2048), nullable=False, unique=True, index=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False, default="")
    source: Mapped[str] = mapped_column(String(128), nullable=False, default="", index=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=False), nullable=True)
    lang: Mapped[str] = mapped_column(String(8), nullable=False, default="en")
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=False), nullable=False)
    # SQL Server 没有专用 JSON 类型；这里直接存 JSON 字符串
    raw_meta: Mapped[str | None] = mapped_column(Text, nullable=True)
