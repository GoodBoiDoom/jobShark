"""Context vault writer - stores project docs, decisions, tasks, run logs."""

import datetime
from pathlib import Path
from typing import Optional
from job_shark.config.settings import get_settings

settings = get_settings()
CONTEXT_VAULT = settings.context_vault_path
RUNS_DIR = CONTEXT_VAULT / "runs"


def ensure_context_vault():
    """Create context vault structure if it doesn't exist."""
    CONTEXT_VAULT.mkdir(parents=True, exist_ok=True)
    RUNS_DIR.mkdir(parents=True, exist_ok=True)

    if not (CONTEXT_VAULT / "architecture.md").exists():
        (CONTEXT_VAULT / "architecture.md").write_text(
            f"# JobShark Architecture\n\n**Created:** {datetime.date.today()}\n\nSee decisions.md for ADRs."
        )

    if not (CONTEXT_VAULT / "decisions.md").exists():
        (CONTEXT_VAULT / "decisions.md").write_text(
            f"# Architecture Decision Records\n\n**Created:** {datetime.date.today()}\n\n"
            "| Date | Decision | Rationale | Status |\n"
            "|------|----------|-----------|--------|\n"
        )

    if not (CONTEXT_VAULT / "tasks.md").exists():
        (CONTEXT_VAULT / "tasks.md").write_text(
            f"# JobShark Task Board\n\n**Created:** {datetime.date.today()}\n\n"
            "## Backlog\n- [ ] Initialize project\n"
        )

    if not (CONTEXT_VAULT / "notes.md").exists():
        (CONTEXT_VAULT / "notes.md").write_text(
            f"# JobShark Notes\n\n**Created:** {datetime.date.today()}\n\nScratchpad for research and ideas."
        )


def log_run(
    run_id: str,
    phase: str,
    metrics: dict,
    errors: list[str],
    notes: str = "",
) -> Path:
    ensure_context_vault()
    today = datetime.date.today()
    timestamp = datetime.datetime.now().strftime("%H-%M-%S")
    filename = f"{today}_{timestamp}_{run_id}_{phase}.md"
    filepath = RUNS_DIR / filename

    content = f"""# Run Log: {run_id} - {phase}

**Date:** {today}
**Time:** {timestamp}
**Phase:** {phase}
**Run ID:** {run_id}

## Metrics
"""

    for key, value in metrics.items():
        content += f"- **{key}:** {value}\n"

    if errors:
        content += "\n## Errors\n"
        for err in errors:
            content += f"- {err}\n"

    if notes:
        content += f"\n## Notes\n{notes}\n"

    filepath.write_text(content)
    return filepath


def append_decision(decision: str, rationale: str, status: str = "Accepted") -> None:
    ensure_context_vault()
    today = datetime.date.today()
    line = f"| {today} | {decision} | {rationale} | {status} |\n"
    with open(CONTEXT_VAULT / "decisions.md", "a") as f:
        f.write(line)


def update_tasks(task_updates: list[tuple[str, str]]) -> None:
    ensure_context_vault()
    filepath = CONTEXT_VAULT / "tasks.md"
    content = filepath.read_text()

    status_markers = {
        "backlog": "- [ ]",
        "in_progress": "- [~]",
        "done": "- [x]",
        "blocked": "- [!]",
    }

    for task_text, status in task_updates:
        marker = status_markers.get(status, "- [ ]")
        old_pattern = f"- [ ] {task_text}"
        new_line = f"{marker} {task_text}"
        if old_pattern in content:
            content = content.replace(old_pattern, new_line, 1)
        else:
            section = f"## {status.replace('_', ' ').title()}\n"
            if section not in content:
                content += f"\n{section}"
            content += f"{new_line}\n"

    filepath.write_text(content)


def add_note(note: str, section: str = "General") -> None:
    ensure_context_vault()
    filepath = CONTEXT_VAULT / "notes.md"
    today = datetime.date.today()
    timestamp = datetime.datetime.now().strftime("%H:%M")
    entry = f"\n## {section} ({today} {timestamp})\n{note}\n"
    with open(filepath, "a") as f:
        f.write(entry)