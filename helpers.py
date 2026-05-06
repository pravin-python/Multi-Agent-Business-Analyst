"""
utils/helpers.py
----------------
Helper utilities: file I/O, JSON formatting, requirement packaging.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from config import OUTPUT_DIR
from utils.logger import get_logger

logger = get_logger(__name__)


# ──────────────────────────────────────────────
# File Utilities
# ──────────────────────────────────────────────

def save_json(data: dict[str, Any], filename: str) -> Path:
    """
    Save a dictionary as a formatted JSON file in the OUTPUT_DIR.

    Args:
        data: Dictionary to serialize.
        filename: Target filename (without extension).

    Returns:
        Path to the saved file.
    """
    path = OUTPUT_DIR / f"{filename}.json"
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    logger.info("Saved → %s", path)
    return path


def save_markdown(content: str, filename: str) -> Path:
    """
    Save a Markdown string to the OUTPUT_DIR.

    Args:
        content: Markdown-formatted string.
        filename: Target filename (without extension).

    Returns:
        Path to the saved file.
    """
    path = OUTPUT_DIR / f"{filename}.md"
    path.write_text(content, encoding="utf-8")
    logger.info("Saved → %s", path)
    return path


# ──────────────────────────────────────────────
# Timestamp
# ──────────────────────────────────────────────

def utc_now_str() -> str:
    """Return current UTC timestamp as ISO-8601 string."""
    return datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")


def slug(text: str) -> str:
    """Convert a project name to a safe filename slug."""
    return text.lower().strip().replace(" ", "_").replace("/", "-")[:60]


# ──────────────────────────────────────────────
# Requirement Packager
# ──────────────────────────────────────────────

def build_requirement_context(requirement_text: str, metadata: dict[str, Any]) -> str:
    """
    Build a structured context string to pass to agents.

    Args:
        requirement_text: Raw client requirement.
        metadata: Project metadata dict (name, type, priority, etc.).

    Returns:
        Formatted multi-line context string.
    """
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
