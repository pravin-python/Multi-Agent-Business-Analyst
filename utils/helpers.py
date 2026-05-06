"""
utils/helpers.py
----------------
Helper utilities: file I/O, JSON formatting, requirement packaging,
and run-scoped output directory management.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from config import OUTPUT_DIR
from utils.logger import get_logger

logger = get_logger(__name__)

# ──────────────────────────────────────────────
# Run-scoped Output Directory
# ──────────────────────────────────────────────

_current_run_dir: Path = OUTPUT_DIR


def set_run_dir(path: Path) -> None:
    """Set the output directory for the current pipeline run."""
    global _current_run_dir
    path.mkdir(parents=True, exist_ok=True)
    _current_run_dir = path
    logger.info("Run output directory: %s", path)


def get_run_dir() -> Path:
    """Return the current run's output directory."""
    return _current_run_dir


def make_run_dir(project_name: str, run_id: str | None = None) -> Path:
    """
    Create and return a versioned output subdirectory for a run.

    Format:
        - outputs/<slug>_<YYYYMMDD_HHMMSS>/
        - outputs/<run_id>_<slug>_<YYYYMMDD_HHMMSS>/   (when run_id is provided)
    """
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    safe_name = slug(project_name)
    prefix = f"{run_id}_" if run_id else ""
    run_dir = OUTPUT_DIR / f"{prefix}{safe_name}_{timestamp}"
    run_dir.mkdir(parents=True, exist_ok=True)
    set_run_dir(run_dir)
    return run_dir


# ──────────────────────────────────────────────
# File Utilities
# ──────────────────────────────────────────────

def save_json(data: dict[str, Any], filename: str) -> Path:
    """Save a dictionary as formatted JSON in the current run directory."""
    path = _current_run_dir / f"{filename}.json"
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    logger.info("Saved → %s", path)
    return path


def save_markdown(content: str, filename: str) -> Path:
    """Save a Markdown string to the current run directory."""
    path = _current_run_dir / f"{filename}.md"
    path.write_text(content, encoding="utf-8")
    logger.info("Saved → %s", path)
    return path


# ──────────────────────────────────────────────
# Timestamp
# ──────────────────────────────────────────────

def utc_now_str() -> str:
    """Return current UTC timestamp as ISO-8601 string."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def slug(text: str) -> str:
    """
    Convert a project name to a safe filename slug.
    Strips all characters that are illegal in Windows paths: \\ / : * ? " < > |
    Also collapses repeated underscores and trims to 60 chars.
    """
    import re
    safe = re.sub(r'[\\/:*?"<>|]', "", text)   # remove Windows-illegal chars
    safe = safe.strip().lower()
    safe = re.sub(r"[\s]+", "_", safe)           # spaces → underscore
    safe = re.sub(r"_+", "_", safe)              # collapse repeated underscores
    safe = safe.strip("_")                        # trim leading/trailing underscores
    return safe[:60]


# ──────────────────────────────────────────────
# Requirement Packager
# ──────────────────────────────────────────────

def build_requirement_context(requirement_text: str, metadata: dict[str, Any]) -> str:
    """Build a structured context string to pass to agents."""
    lines = [
        "## Client Requirement Context",
        "",
        f"**Project Name**: {metadata.get('project_name', 'N/A')}",
        f"**Project Type**: {metadata.get('project_type', 'N/A')}",
        f"**Priority**: {metadata.get('priority', 'N/A')}",
        f"**Client**: {metadata.get('client_name', 'N/A')}",
        f"**Deadline**: {metadata.get('deadline', 'TBD')}",
        "",
        "## Requirement Description",
        "",
        requirement_text.strip(),
    ]

    if ctx := metadata.get("additional_context"):
        lines += ["", "## Additional Context", "", ctx.strip()]

    return "\n".join(lines)
