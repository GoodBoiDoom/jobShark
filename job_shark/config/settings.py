"""Hardcoded configuration for MVP discovery pipeline."""

from pathlib import Path
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Runtime settings from environment variables."""

    tavily_api_key: str = ""
    gmail_client_id: str = ""
    gmail_client_secret: str = ""
    gmail_refresh_token: str = ""

    # Vault paths
    context_vault_path: Path = Path("/home/om/Obsidian/JobShark")
    opportunities_vault_path: Path = Path.home() / "Documents" / "opp"

    # Database
    database_url: str = "sqlite:///job_shark.db"

    # Search settings
    tavily_search_depth: str = "advanced"
    tavily_max_results: int = 5
    max_concurrent_verifications: int = 5
    verification_timeout_seconds: int = 15

    # Scoring thresholds
    shortlist_threshold: int = 75

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache
def get_settings() -> Settings:
    return Settings()


# ──────────────────────────────────────────────────────────────
# HARDCODED CANDIDATE PROFILE (MVP)
# ──────────────────────────────────────────────────────────────

CANDIDATE_SKILLS = {
    "languages": ["Python", "JavaScript", "TypeScript"],
    "frontend": ["React", "HTML/CSS", "Tailwind"],
    "backend": ["PostgreSQL", "SQLAlchemy", "FastAPI", "Redis"],
    "tools": ["Docker", "Git", "Linux", "GitHub Actions", "VS Code"],
    "platforms": ["AWS", "Vercel"],
}

CANDIDATE_ROLES = [
    "Software Engineering Intern",
    "Backend Developer Intern",
    "Full Stack Developer Intern",
    "Python Developer Intern",
]

CANDIDATE_LOCATIONS = [
    "Remote",
    "Germany",
    "Netherlands",
    "United Kingdom",
    "Europe",
]

CANDIDATE_DOMAINS = [
    "SaaS",
    "Fintech",
    "AI/ML",
    "Developer Tools",
    "Cloud Infrastructure",
]

# Generated search queries from the above preferences (reduced for speed)
SEARCH_QUERIES = [
    "Software Engineering Intern Python Remote 2025",
    "Backend Developer Intern Python PostgreSQL 2025",
    "Full Stack Developer Intern React TypeScript 2025",
    "Python Developer Intern Remote Europe 2025",
    "Software Engineering Intern Germany 2025",
]


def get_search_queries() -> list[str]:
    """Return the list of search queries for Tavily."""
    return SEARCH_QUERIES


def get_candidate_skills_flat() -> list[str]:
    """Return all skills as a flat list for matching."""
    skills = []
    for category in CANDIDATE_SKILLS.values():
        skills.extend(category)
    return skills