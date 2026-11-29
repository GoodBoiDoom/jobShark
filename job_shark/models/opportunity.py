"""Opportunity data models."""

from datetime import datetime
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field, HttpUrl
from uuid import uuid4


class OpportunityStatus(str, Enum):
    DISCOVERED = "discovered"
    NEEDS_VERIFICATION = "needs_verification"
    VERIFIED = "verified"
    ELIGIBLE = "eligible"
    POTENTIALLY_ELIGIBLE = "potentially_eligible"
    INELIGIBLE = "ineligible"
    SHORTLISTED = "shortlisted"
    AWAITING_APPROVAL = "awaiting_approval"
    PREPARING_APPLICATION = "preparing_application"
    READY_TO_SUBMIT = "ready_to_submit"
    APPLIED = "applied"
    SUBMISSION_FAILED = "submission_failed"
    MANUAL_ACTION_REQUIRED = "manual_action_required"
    REJECTED = "rejected"
    INTERVIEW = "interview"
    OFFER = "offer"
    EXPIRED = "expired"
    WITHDRAWN = "withdrawn"
    SKIPPED = "skipped"


class SearchQuery(BaseModel):
    query: str
    generated_at: datetime = Field(default_factory=datetime.utcnow)
    source_preferences: list[str] = Field(default_factory=list)


class RawSearchResult(BaseModel):
    title: str
    url: HttpUrl
    content: str
    score: float
    source: str = "tavily"
    query: str
    raw_data: dict = Field(default_factory=dict)


class VerifiedOpportunity(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4())[:8])
    title: str
    company: str
    location: str
    work_mode: str = "unknown"
    url: HttpUrl
    apply_url: Optional[HttpUrl] = None
    description: str = ""
    requirements: list[str] = Field(default_factory=list)
    responsibilities: list[str] = Field(default_factory=list)
    benefits: list[str] = Field(default_factory=list)
    deadline: Optional[datetime] = None
    posted_date: Optional[datetime] = None
    is_open: bool = True
    verification_notes: str = ""
    verified_at: datetime = Field(default_factory=datetime.utcnow)
    source_query: str = ""


class ScoredOpportunity(VerifiedOpportunity):
    match_score: int = 0
    score_breakdown: dict[str, int] = Field(default_factory=dict)
    match_analysis: str = ""
    missing_requirements: list[str] = Field(default_factory=list)
    status: OpportunityStatus = OpportunityStatus.DISCOVERED
    scored_at: datetime = Field(default_factory=datetime.utcnow)

    def to_obsidian_frontmatter(self) -> dict:
        return {
            "company": self.company,
            "role": self.title,
            "location": self.location,
            "work_mode": self.work_mode,
            "source": "Tavily → Verified",
            "url": str(self.url),
            "apply_url": str(self.apply_url) if self.apply_url else None,
            "match_score": self.match_score,
            "status": self.status.value,
            "discovered": self.verified_at.date().isoformat(),
            "deadline": self.deadline.date().isoformat() if self.deadline else None,
            "posted_date": self.posted_date.date().isoformat() if self.posted_date else None,
            "is_open": self.is_open,
        }