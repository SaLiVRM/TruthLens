from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings


class Base(DeclarativeBase):
    pass


def _engine():
    return create_engine(
        get_settings().database_url,
        pool_pre_ping=True,
        pool_recycle=3600,
    )


engine = _engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        # SQL Server 连接的默认数据库可能不是 truthlens；
        # 为保证所有查询都落在同一库，这里每次会话先切到 truthlens。
        db.execute(text("USE truthlens;"))
        yield db
    finally:
        db.close()


def init_db() -> None:
    # MVP：首次启动建表。后续可换 Alembic 迁移。
    from app.models import article, extraction, media_trust, score  # noqa: F401
    from app.models import user_models  # noqa: F401
    from app.models import dashboard_config  # noqa: F401
    from app.models import edge_node  # noqa: F401

    # 连接默认库（通常是 master）。若 truthlens 不存在则创建，并切换到 truthlens 后建表。
    # 注意：SQL Server 不允许在事务中执行 CREATE DATABASE，因此这里使用 autocommit。
    with engine.connect() as raw_conn:
        conn = raw_conn.execution_options(isolation_level="AUTOCOMMIT")
        conn.exec_driver_sql("IF DB_ID('truthlens') IS NULL CREATE DATABASE truthlens;")
        conn.exec_driver_sql("USE truthlens;")
        Base.metadata.create_all(bind=conn)

        # 种子数据：媒体可信度（尽量少、够演示）
        # 若表已存在就不重复写。
        # 注意：这里用 SQL Server 的 IF NOT EXISTS，避免在 Python 再判断。
        conn.exec_driver_sql(
            """
IF NOT EXISTS (SELECT 1 FROM media_trust)
BEGIN
    INSERT INTO media_trust(source_key, trust_score, created_at, updated_at)
    VALUES
      ('reuters', 0.95, GETUTCDATE(), GETUTCDATE()),
      ('ap', 0.90, GETUTCDATE(), GETUTCDATE()),
      ('bbc', 0.92, GETUTCDATE(), GETUTCDATE()),
      ('cnn', 0.85, GETUTCDATE(), GETUTCDATE()),
      ('unknown', 0.45, GETUTCDATE(), GETUTCDATE());
END
"""
        )
