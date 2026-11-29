"""Opportunities vault writer - stores discovered opportunities, applications, reports."""

import datetime
import hashlib
from pathlib import Path
from typing import Optional
from job_shark.config.settings import get_settings
from job_shark.models.opportunity import ScoredOpportunity, OpportunityStatus

settings = get_settings()
OPP_VAULT = settings.opportunities_vault_path


def ensure_opportunities_vault():
    dirs = [
        "Candidate/evidence",
        "Opportunities/Discovered",
        "Opportunities/Shortlisted",
        "Opportunities/Applied",
        "Opportunities/Rejected",
        "Opportunities/Expired",
        "Applications/Resume Versions",
        "Applications/Cover Letters",
        "Applications/Submission Receipts",
        "Reports",
    ]
    for d in dirs:
        (OPP_VAULT / d).mkdir(parents=True, exist_ok=True)

    _create_starter_files()


def _create_starter_files():
    today = datetime.date.today()

    profile_path = OPP_VAULT / "Candidate" / "profile.md"
    if not profile_path.exists():
        profile_path.write_text(f"""# Candidate Profile

**Source:** Hardcoded (MVP)
**Last Updated:** {today}

## Skills
- **Languages:** Python, JavaScript, TypeScript
- **Frontend:** React, HTML/CSS, Tailwind
- **Backend:** PostgreSQL, SQLAlchemy, FastAPI, Redis
- **Tools:** Docker, Git, Linux, GitHub Actions, VS Code
- **Platforms:** AWS, Vercel

## Target Roles
- Software Engineering Intern
- Backend Developer Intern
- Full Stack Developer Intern
- Python Developer Intern

## Preferred Locations
- Remote
- Germany
- Netherlands
- United Kingdom
- Europe

## Domains of Interest
- SaaS
- Fintech
- AI/ML
- Developer Tools
- Cloud Infrastructure
""")

    dashboard_path = OPP_VAULT / "Dashboard.md"
    if not dashboard_path.exists():
        dashboard_path.write_text(f"""# JobShark Dashboard

**Last Run:** Never
**Last Updated:** {today}

## Quick Stats
| Metric | Count |
|--------|-------|
| Discovered | 0 |
| Shortlisted | 0 |
| Applied | 0 |
| Rejected | 0 |

## Recent Opportunities
*None yet — run discovery to populate*

## Recent Runs
*No runs recorded*

---
*Run `python -m job_shark discover` to start a discovery cycle.*
""")

    config_path = OPP_VAULT / "Agent-Config.md"
    if not config_path.exists():
        config_path.write_text(f"""# Agent Configuration

**Updated:** {today}

## Discovery Agent
- Search provider: Tavily
- Search depth: advanced
- Max results/query: 5
- Queries: 5 (generated from hardcoded prefs)

## Evaluation Agent
- Scoring weights:
  - Technical skill match: 30%
  - Role relevance: 20%
  - Location preference: 15%
  - Domain match: 15%
  - Recency: 10%
  - Eligibility: 10% (hard filter)
- Shortlist threshold: 75
- Hard filters: visa requirements, degree level, graduation date

## Verification Agent
- Browser: Playwright Chromium (headless)
- Wait strategy: networkidle
- Timeout: 15s/page
- Max concurrent: 5
- Extract: title, company, location, description, requirements, deadline, apply_url, open_status
""")


def _slugify(text: str, max_len: int = 80) -> str:
    text = text.lower()
    text = text.replace(" ", "-")
    text = "".join(c for c in text if c.isalnum() or c in "-_")
    while "--" in text:
        text = text.replace("--", "-")
    return text[:max_len].strip("-")


def _generate_filename(opp: ScoredOpportunity) -> str:
    company_slug = _slugify(opp.company)
    role_slug = _slugify(opp.title)
    url_hash = hashlib.md5(str(opp.url).encode()).hexdigest()[:8]
    date_str = opp.verified_at.strftime("%Y%m%d")
    return f"{date_str}_{company_slug}_{role_slug}_{url_hash}.md"


def _get_status_folder(status: OpportunityStatus) -> str:
    mapping = {
        OpportunityStatus.DISCOVERED: "Discovered",
        OpportunityStatus.NEEDS_VERIFICATION: "Discovered",
        OpportunityStatus.VERIFIED: "Discovered",
        OpportunityStatus.ELIGIBLE: "Shortlisted",
        OpportunityStatus.POTENTIALLY_ELIGIBLE: "Shortlisted",
        OpportunityStatus.INELIGIBLE: "Discovered",
        OpportunityStatus.SHORTLISTED: "Shortlisted",
        OpportunityStatus.AWAITING_APPROVAL: "Shortlisted",
        OpportunityStatus.PREPARING_APPLICATION: "Shortlisted",
        OpportunityStatus.READY_TO_SUBMIT: "Shortlisted",
        OpportunityStatus.APPLIED: "Applied",
        OpportunityStatus.SUBMISSION_FAILED: "Applied",
        OpportunityStatus.MANUAL_ACTION_REQUIRED: "Shortlisted",
        OpportunityStatus.REJECTED: "Rejected",
        OpportunityStatus.INTERVIEW: "Applied",
        OpportunityStatus.OFFER: "Applied",
        OpportunityStatus.EXPIRED: "Expired",
        OpportunityStatus.WITHDRAWN: "Rejected",
        OpportunityStatus.SKIPPED: "Discovered",
    }
    return mapping.get(status, "Discovered")


def write_opportunity(opp: ScoredOpportunity) -> Path:
    ensure_opportunities_vault()

    folder = _get_status_folder(opp.status)
    filename = _generate_filename(opp)
    filepath = OPP_VAULT / "Opportunities" / folder / filename

    fm = opp.to_obsidian_frontmatter()
    fm_lines = ["---"]
    for key, value in fm.items():
        if value is not None:
            if isinstance(value, str) and ":" in value:
                fm_lines.append(f'{key}: "{value}"')
            else:
                fm_lines.append(f"{key}: {value}")
    fm_lines.append("---")
    frontmatter = "\n".join(fm_lines)

    body = f"""# {opp.title} @ {opp.company}

## Overview
- **Company:** {opp.company}
- **Role:** {opp.title}
- **Location:** {opp.location} ({opp.work_mode})
- **Source:** {fm.get('source', 'Tavily → Verified')}
- **URL:** {opp.url}
- **Apply URL:** {opp.apply_url or 'Not found'}
- **Match Score:** {opp.match_score}/100
- **Status:** {opp.status.value}
- **Discovered:** {opp.verified_at.date().isoformat()}
- **Deadline:** {opp.deadline.date().isoformat() if opp.deadline else 'Not specified'}
- **Posted:** {opp.posted_date.date().isoformat() if opp.posted_date else 'Unknown'}
- **Still Open:** {'Yes' if opp.is_open else 'No'}

## Job Description
{opp.description or '*No description extracted*'}

## Requirements
"""

    if opp.requirements:
        for req in opp.requirements:
            body += f"- {req}\n"
    else:
        body += "*No specific requirements extracted*\n"

    body += "\n## Responsibilities\n"
    if opp.responsibilities:
        for resp in opp.responsibilities:
            body += f"- {resp}\n"
    else:
        body += "*No responsibilities extracted*\n"

    body += "\n## Benefits\n"
    if opp.benefits:
        for ben in opp.benefits:
            body += f"- {ben}\n"
    else:
        body += "*No benefits extracted*\n"

    body += f"""

## Candidate Match Analysis
{opp.match_analysis or '*No analysis available*'}

## Missing Requirements
"""
    if opp.missing_requirements:
        for miss in opp.missing_requirements:
            body += f"- ❌ {miss}\n"
    else:
        body += "*No critical missing requirements identified*\n"

    body += f"""

## Score Breakdown
"""
    for criterion, score in opp.score_breakdown.items():
        body += f"- **{criterion}:** {score}/100\n"

    body += f"""

## Verification Notes
{opp.verification_notes or '*No verification notes*'}

---
*Generated by JobShark Discovery Agent*
"""

    content = frontmatter + "\n" + body
    filepath.write_text(content)
    return filepath


def update_dashboard(
    discovered_count: int = 0,
    shortlisted_count: int = 0,
    applied_count: int = 0,
    rejected_count: int = 0,
    run_summary: str = "",
) -> None:
    ensure_opportunities_vault()
    dashboard_path = OPP_VAULT / "Dashboard.md"
    today = datetime.date.today()
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")

    content = f"""# JobShark Dashboard

**Last Run:** {timestamp}
**Last Updated:** {today}

## Quick Stats
| Metric | Count |
|--------|-------|
| Discovered | {discovered_count} |
| Shortlisted | {shortlisted_count} |
| Applied | {applied_count} |
| Rejected | {rejected_count} |

## Recent Opportunities
*Run discovery to populate*

## Recent Runs
{run_summary or '*No runs recorded*'}

---
*Run `python -m job_shark discover` to start a discovery cycle.*
"""
    dashboard_path.write_text(content)


def write_run_report(
    run_id: str,
    metrics: dict,
    opportunities: list[ScoredOpportunity],
    errors: list[str],
) -> Path:
    ensure_opportunities_vault()
    today = datetime.date.today()
    timestamp = datetime.datetime.now().strftime("%H-%M-%S")
    filename = f"{today}_{timestamp}_{run_id}_report.md"
    filepath = OPP_VAULT / "Reports" / filename

    shortlisted = [o for o in opportunities if o.status == OpportunityStatus.SHORTLISTED]
    discovered = [o for o in opportunities if o.status == OpportunityStatus.DISCOVERED]

    content = f"""# Discovery Run Report: {run_id}

**Date:** {today}
**Time:** {timestamp}
**Run ID:** {run_id}

## Summary Metrics
"""

    for key, value in metrics.items():
        content += f"- **{key}:** {value}\n"

    content += f"""

## Shortlisted Opportunities ({len(shortlisted)})
"""
    for opp in shortlisted:
        content += f"- **[{opp.title} @ {opp.company}]({opp.url})** — Score: {opp.match_score}/100\n"

    content += f"""

## Discovered Opportunities ({len(discovered)})
"""
    for opp in discovered:
        content += f"- **[{opp.title} @ {opp.company}]({opp.url})** — Score: {opp.match_score}/100\n"

    if errors:
        content += "\n## Errors\n"
        for err in errors:
            content += f"- {err}\n"

    filepath.write_text(content)
    return filepath