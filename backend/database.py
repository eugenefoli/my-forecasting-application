from sqlalchemy import create_engine, Column, String, DateTime, Text, JSON
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from datetime import datetime, timezone

from config import settings

engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False} if "sqlite" in settings.database_url else {},
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


class ForecastJob(Base):
    __tablename__ = "forecast_jobs"

    id = Column(String, primary_key=True)
    status = Column(String, default="pending")          # pending | running | done | failed
    dataset_name = Column(String, nullable=True)
    config = Column(JSON, nullable=True)                # request config snapshot
    result = Column(JSON, nullable=True)                # per-series results
    error = Column(Text, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc),
                        onupdate=lambda: datetime.now(timezone.utc))


def create_tables() -> None:
    Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
