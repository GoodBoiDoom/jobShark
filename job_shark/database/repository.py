"""Database repository for CRUD operations."""

import json
import hashlib
from datetime import datetime
from typing import Optional
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from job_shark.config.settings import get_settings
from job_shark.database.models import Base, OpportunityRecord, RunRecord, ApplicationRecord, AuditEvent

settings = get_settings()

engine = create_engine(settings.database_url, echo=False)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


def init_db():
    Base.metadata.create_all(bind=engine)


def get_session() -> Session:
    return SessionLocal()


def url_hash(url: str) -> str:
    return hashlib.md5(url.encode()).hexdigest()[:16]


def normalize_company(name: str) -> str:
    name = name.lower().strip()
    for suffix in ["inc.", "inc", "gmbh", "ltd", "llc", "corp.", "corp", "co.", "co"]:
        name = name.replace(suffix, "")
    name = name.replace(".", "").replace(",", "").strip()
    return name


class OpportunityRepository:
    def __init__(self, session: Optional[Session] = None):
        self.session = session or get_session()
        self._owns_session = session is None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self._owns_session:
            if exc_type:
                self.session.rollback()
            else:
                self.session.commit()
            self.session.close()

    def exists(self, company: str, url: str) -> bool:
        company_norm = normalize_company(company)
        url_h = url_hash(url)
        stmt = select(OpportunityRecord).where(
            OpportunityRecord.company_normalized == company_norm,
            OpportunityRecord.url_hash == url_h,
        )
        return self.session.execute(stmt).scalar_one_or_none() is not None

    def get_by_id(self, opp_id: str) -> Optional[OpportunityRecord]:
        return self.session.get(OpportunityRecord, opp_id)

    def upsert(self, record: OpportunityRecord) -> OpportunityRecord:
        existing = self.session.get(OpportunityRecord, record.id)
        if existing:
            for attr in [
                "title", "company", "location", "work_mode", "apply_url",
                "description", "requirements", "responsibilities", "benefits",
                "deadline", "posted_date", "is_open", "match_score",
                "score_breakdown", "match_analysis", "missing_requirements",
                "status", "verification_notes", "updated_at",
            ]:
                setattr(existing, attr, getattr(record, attr))
            return existing
        else:
            self.session.add(record)
            return record

    def get_by_status(self, status: str) -> list[OpportunityRecord]:
        stmt = select(OpportunityRecord).where(OpportunityRecord.status == status)
        return list(self.session.execute(stmt).scalars().all())

    def count_by_status(self) -> dict[str, int]:
        from sqlalchemy import func
        stmt = select(OpportunityRecord.status, func.count(OpportunityRecord.id)).group_by(OpportunityRecord.status)
        return dict(self.session.execute(stmt).all())


class RunRepository:
    def __init__(self, session: Optional[Session] = None):
        self.session = session or get_session()
        self._owns_session = session is None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self._owns_session:
            if exc_type:
                self.session.rollback()
            else:
                self.session.commit()
            self.session.close()

    def create_run(self, run_id: str, phase: str) -> RunRecord:
        record = RunRecord(id=run_id, phase=phase)
        self.session.add(record)
        return record

    def finish_run(self, run_id: str, metrics: dict, errors: list, duration: float):
        record = self.session.get(RunRecord, run_id)
        if record:
            record.metrics = json.dumps(metrics)
            record.errors = json.dumps(errors)
            record.finished_at = datetime.utcnow()
            record.duration_seconds = int(duration)


def create_opportunity_record(opp) -> OpportunityRecord:
    import uuid
    return OpportunityRecord(
        id=str(uuid.uuid4())[:8],
        title=opp.title,
        company=opp.company,
        company_normalized=normalize_company(opp.company),
        location=opp.location,
        work_mode=opp.work_mode,
        url=str(opp.url),
        url_hash=url_hash(str(opp.url)),
        apply_url=str(opp.apply_url) if opp.apply_url else None,
        description=opp.description,
        requirements=json.dumps(opp.requirements),
        responsibilities=json.dumps(opp.responsibilities),
        benefits=json.dumps(opp.benefits),
        deadline=opp.deadline,
        posted_date=opp.posted_date,
        is_open=opp.is_open,
        match_score=opp.match_score,
        score_breakdown=json.dumps(opp.score_breakdown),
        match_analysis=opp.match_analysis,
        missing_requirements=json.dumps(opp.missing_requirements),
        status=opp.status.value,
        source_query=opp.source_query,
        verification_notes=opp.verification_notes,
        verified_at=opp.verified_at,
    )