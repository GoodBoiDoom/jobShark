"""Candidate profile models."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, HttpUrl
from uuid import uuid4


class Evidence(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4())[:8])
    claim: str
    source_type: str
    source_url: Optional[HttpUrl] = None
    supporting_details: str = ""
    confidence: float = 0.5
    verification_status: str = "unverified"
    collected_at: datetime = Field(default_factory=datetime.utcnow)
    is_self_reported: bool = False


class CandidateProfile(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4())[:8])
    name: Optional[str] = None
    email: Optional[str] = None
    location: Optional[str] = None
    github_url: Optional[HttpUrl] = None
    linkedin_url: Optional[HttpUrl] = None
    credly_url: Optional[HttpUrl] = None
    portfolio_url: Optional[HttpUrl] = None

    education: list[dict] = Field(default_factory=list)
    experience: list[dict] = Field(default_factory=list)
    projects: list[dict] = Field(default_factory=list)

    skills: dict[str, list[str]] = Field(default_factory=dict)
    certifications: list[dict] = Field(default_factory=list)

    preferred_roles: list[str] = Field(default_factory=list)
    preferred_locations: list[str] = Field(default_factory=list)
    preferred_work_modes: list[str] = Field(default_factory=list)
    preferred_domains: list[str] = Field(default_factory=list)
    excluded_companies: list[str] = Field(default_factory=list)
    compensation_min: Optional[int] = None
    availability_start: Optional[datetime] = None
    internship_duration_months: Optional[int] = None
    work_authorization: list[str] = Field(default_factory=list)
    application_language: str = "English"

    evidence: list[Evidence] = Field(default_factory=list)
    last_researched: Optional[datetime] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    def get_all_skills_flat(self) -> list[str]:
        skills = []
        for skill_list in self.skills.values():
            skills.extend(skill_list)
        return skills

    def add_evidence(self, evidence: Evidence) -> None:
        self.evidence.append(evidence)
        self.update_at = datetime.utcnow()