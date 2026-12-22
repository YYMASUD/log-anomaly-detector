"""SQLAlchemy models used by the pipeline."""

from datetime import datetime, timezone

from sqlalchemy import DateTime, Float, Integer, JSON, String, Text, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker


class Base(DeclarativeBase):
    """Declarative model base."""


class ParsedLog(Base):
    """A masked, parsed application event."""

    __tablename__ = "parsed_logs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    template_id: Mapped[str] = mapped_column(String(64), index=True)
    template: Mapped[str] = mapped_column(Text)
    level: Mapped[str] = mapped_column(String(16), default="INFO")
    service: Mapped[str] = mapped_column(String(128), default="unknown", index=True)
    request_id: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    parameters: Mapped[list[str]] = mapped_column(JSON, default=list)
    payload: Mapped[dict[str, object]] = mapped_column(JSON, default=dict)


class AnomalyRecord(Base):
    """A detector result presented as an incident."""

    __tablename__ = "anomalies"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    detectors_triggered: Mapped[list[str]] = mapped_column(JSON, default=list)
    templates_involved: Mapped[list[str]] = mapped_column(JSON, default=list)
    severity: Mapped[str] = mapped_column(String(16), index=True)
    score: Mapped[float] = mapped_column(Float)
    root_cause: Mapped[str | None] = mapped_column(Text, nullable=True)
    feedback: Mapped[str | None] = mapped_column(String(32), nullable=True)
    resolution_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    rca_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    dependency_order: Mapped[list[str]] = mapped_column(JSON, default=list)
    similar_incidents: Mapped[list[dict[str, object]]] = mapped_column(JSON, default=list)
    deployment_correlated: Mapped[bool] = mapped_column(default=False)
    llm_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    affected_services: Mapped[list[str]] = mapped_column(JSON, default=list)


class GroundTruthEvent(Base):
    """Start/end event for a demo chaos scenario."""

    __tablename__ = "ground_truth_events"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    scenario: Mapped[str] = mapped_column(String(64), index=True)
    action: Mapped[str] = mapped_column(String(8))
    event_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


def make_session_factory(database_url: str) -> sessionmaker:
    """Create tables and return a SQLAlchemy session factory."""
    engine = create_engine(database_url, pool_pre_ping=True)
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine, expire_on_commit=False)
