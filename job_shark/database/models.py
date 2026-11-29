"""SQLAlchemy database models."""

from datetime import datetime
from sqlalchemy import (
    Column, String, Integer, DateTime, Text, Boolean, Index, UniqueConstraint
)
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class OpportunityRecord(Base):
    __tablename__ = "opportunities"

    id = Column(String(32), primary_key=True)
    title = Column(String(500), nullable=False)
    company = Column(String(200), nullable=False)
    company_normalized = Column(String(200), nullable=False)
    location = Column(String(200))
    work_mode = Column(String(50))
    url = Column(String(1000), nullable=False)
    url_hash = Column(String(32), nullable=False)
    apply_url = Column(String(1000))
    description = Column(Text)
    requirements = Column(Text)
    responsibilities = Column(Text)
    benefits = Column(Text)
    deadline = Column(DateTime)
    posted_date = Column(DateTime)
    is_open = Column(Boolean, default=True)
    match_score = Column(Integer, default=0)
    score_breakdown = Column(Text)
    match_analysis = Column(Text)
    missing_requirements = Column(Text)
    status = Column(String(50), default="discovered")
    source_query = Column(String(500))
    verification_notes = Column(Text)
    verified_at = Column(DateTime, default=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (
        UniqueConstraint("company_normalized", "url_hash", name="uq_company_url"),
        Index("idx_company_role", "company_normalized", "title"),
        Index("idx_status", "status"),
        Index("idx_score", "match_score"),
    )


class RunRecord(Base):
    __tablename__ = "runs"

    id = Column(String(32), primary_key=True)
    phase = Column(String(50))
    metrics = Column(Text)
    errors = Column(Text)
    started_at = Column(DateTime, default=datetime.utcnow)
    finished_at = Column(DateTime)
    duration_seconds = Column(Integer)


class ApplicationRecord(Base):
    __tablename__ = "applications"

    id = Column(String(32), primary_key=True)
    opportunity_id = Column(String(32), nullable=False)
    resume_version = Column(String(100))
    cover_letter_version = Column(String(100))
    status = Column(String(50), default="preparing")
    approval_record = Column(Text)
    submitted_at = Column(DateTime)
    confirmation_ref = Column(String(200))
    error_details = Column(Text)
    idempotency_key = Column(String(64), unique=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id = Column(String(32), primary_key=True)
    entity_type = Column(String(50))
    entity_id = Column(String(32))
    action = Column(String(50))
    input_ref = Column(Text)
    output_ref = Column(Text)
    result = Column(String(20))
    error_details = Column(Text)
    timestamp = Column(DateTime, default=datetime.utcnow)