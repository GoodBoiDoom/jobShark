# JobShark

Agentic internship discovery & application tool. Built with Python, Tavily[Api for Search], Playwright, and Obsidian[for storage].

## Quick Start

```bash
# 1. Install dependencies
pip install -e ".[dev]"
playwright install chromium

# 2. Configure environment
cp .env.example .env
# Edit .env and add your TAVILY_API_KEY

# 3. Initialize vaults
python -m job_shark init-vaults

# 4. Run discovery
python -m job_shark discover
```

## What It Does

JobShark automates the internship hunting process:

1. **Search** — Queries Tavily with role/skill/location preferences
2. **Verify** — Visits each listing with Playwright to extract full job details
3. **Score** — Ranks opportunities against your profile (skills, role, location, domain, recency)
4. **Store** — Saves structured Markdown files to an Obsidian vault with frontmatter
5. **Report** — Generates run summaries and dashboards

## Project Structure

```
job_shark/
├── config/           # Settings & hardcoded candidate profile
├── models/           # Pydantic data models
├── integrations/     # External service clients
│   ├── search/       # Tavily search
│   ├── browser/      # Playwright verification
│   └── obsidian/     # Dual vault writers
├── agents/           # Pipeline agents
│   ├── discovery/    # Search → verify → evaluate
│   └── evaluation/   # Scoring logic
├── database/         # SQLite + SQLAlchemy (audit trail)
├── scripts/          # CLI entry points
└── main.py           # Main CLI
```

## Dual Obsidian Vaults

| Vault | Path | Purpose |
|-------|------|---------|
| **Context** | `/home/om/Obsidian/JobShark` | Architecture, decisions (ADR), tasks, notes, run logs |
| **Opportunities** | `~/Documents/opp` | Discovered opportunities, applications, reports, dashboard |

### Context Vault (`/home/om/Obsidian/JobShark`)
```
JobShark/
├── architecture.md      # System architecture overview
├── decisions.md         # Architecture Decision Records (ADR)
├── tasks.md             # Kanban-style task board
├── notes.md             # Research scratchpad
├── config.md            # Current configuration snapshot
└── runs/                # Per-run logs
    └── YYYY-MM-DD_HH-MM-SS_runid_phase.md
```

### Opportunities Vault (`~/Documents/opp`)
```
opp/
├── Candidate/
│   ├── profile.md              # Your profile (skills, roles, locations)
│   ├── resume-master.md        # Parsed master resume
│   └── evidence/               # Source evidence for claims
├── Opportunities/
│   ├── Discovered/             # Score < 50
│   ├── Shortlisted/            # Score ≥ 75
│   ├── Applied/                # Submitted applications
│   ├── Rejected/               # Rejected/withdrawn
│   └── Expired/                # Past deadline
├── Applications/
│   ├── Resume Versions/        # Tailored resumes per opportunity
│   ├── Cover Letters/          # Generated cover letters
│   └── Submission Receipts/    # Confirmation screenshots/refs
├── Reports/                    # Per-run detailed reports
├── Dashboard.md                # Live stats & recent runs
└── Agent-Config.md             # Current agent settings
```

## Commands

```bash
# Initialize vault structure & database
python -m job_shark init-vaults

# Run discovery pipeline (search → verify → score → store)
python -m job_shark discover

# Show help
python -m job_shark help
```

## Configuration

Edit `job_shark/config/settings.py` to customize:

- **Candidate profile** — Skills, target roles, locations, domains
- **Search queries** — Generated from preferences
- **Scoring weights** — Skill match (30%), role (20%), location (15%), domain (15%), recency (10%), eligibility (10%)
- **Thresholds** — Shortlist ≥ 75, eligible ≥ 50
- **Vault paths** — Context & opportunities vault locations
- **Search limits** — Results per query, timeout, concurrency

### Environment Variables (`.env`)

```bash
# Required
TAVILY_API_KEY=tvly-your-key

# Optional (for email reports)
GMAIL_CLIENT_ID=xxx
GMAIL_CLIENT_SECRET=xxx
GMAIL_REFRESH_TOKEN=xxx
```

Get a Tavily key at [tavily.com](https://tavily.com).

## Example Output

Running `discover` produces Markdown files like:

```markdown
---
company: "Vestval"
role: "Python Developer Intern"
location: "Remote (India)"
work_mode: "remote"
source: "Tavily → Verified"
url: "https://www.vestval.com/careers/python-developer-intern"
match_score: 78
status: "shortlisted"
discovered: "2026-11-29"
---

# Python Developer Intern @ Vestval

## Overview
...

## Candidate Match Analysis
✅ **Matched skills (5):** python, sqlalchemy, fastapi, docker, git
✅ **Role match:** Strong alignment with target roles
✅ **Location:** Matches preferred locations
✅ **Domain:** Matches interest areas

## Score Breakdown
- **Technical Skill Match:** 29/100
- **Role Relevance:** 100/100
- **Location Preference:** 100/100
...
```

## Requirements

- Python 3.12+
- Tavily API key (free tier: 1000 searches/month)
- Obsidian (for viewing vaults)
- Playwright Chromium (auto-installed via `playwright install chromium`)

## Architecture

See `/home/om/Obsidian/JobShark/architecture.md` and `decisions.md` after running `init-vaults`.

## Development

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Lint
ruff check .

# Type check
mypy job_shark
```

## Roadmap (MVP → Full)

- [x] Phase 0: Technical assessment & setup
- [x] Phase 1: Candidate profile (hardcoded)
- [x] Phase 2: Discovery engine (Tavily + Playwright)
- [x] Phase 3: Evaluation & deduplication
- [x] Phase 4: Obsidian integration
- [ ] Phase 5: Resume tailoring engine
- [ ] Phase 6: Application preparation
- [ ] Phase 7: Approval & submission workflow
- [ ] Phase 8: Email reporting
- [ ] Phase 9: Scheduling & recurring runs

## License

MIT
