"""Database layer dùng chung cho cả BE và AI agent.

Cả hai import từ module này để đọc/ghi cùng một PostgreSQL qua DATABASE_URL.
"""
from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from src.config import get_settings

settings = get_settings()

# SQLite cần check_same_thread=False; Postgres thì không.
_connect_args = (
    {"check_same_thread": False}
    if settings.database_url.startswith("sqlite")
    else {}
)

engine = create_engine(
    settings.database_url,
    connect_args=_connect_args,
    pool_pre_ping=True,  # tự kiểm tra connection còn sống trước khi dùng
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    """Base class cho mọi ORM model."""


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency: cấp một session cho mỗi request rồi đóng lại.

    Dùng trong route:
        @router.post("/x")
        def handler(db: Session = Depends(get_db)):
            ...
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Tạo toàn bộ bảng theo model. Gọi lúc khởi động hoặc trong script seed.

    Import tables ở đây để mọi model được đăng ký vào Base.metadata trước khi
    create_all chạy.
    """
    from src.models import tables  # noqa: F401

    Base.metadata.create_all(bind=engine)
