"""
db/crud.py
----------
CRUD helpers for the MABA history SQLite database.

Auto-saves per-agent DOCX files to the run output directory whenever an
agent completes (status == 'completed' and output is non-empty).
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from config import OUTPUT_DIR
from .database import get_db

logger = logging.getLogger(__name__)

# Human-readable titles for each agent (used as DOCX cover-page title)
_AGENT_TITLES: dict[str, str] = {
    "planner_agent":              "Planner — Project Strategy",
    "requirement_analyzer_agent": "Requirements Analysis",
    "task_decomposer_agent":      "Task Decomposition",
    "documentation_agent":        "Documentation (BRD / FRD / SRS)",
    "architecture_agent":         "Technical Architecture",
    "research_agent":             "Research & Feasibility",
    "risk_agent":                 "Risk Register",
    "compliance_agent":           "Compliance Report",
    "user_journey_agent":         "User Journey & Personas",
    "database_schema_agent":      "Database Schema",
    "estimation_agent":           "Estimation & Roadmap",
    "stakeholder_agent":          "Stakeholder & RACI",
    "test_plan_agent":            "Test Plan",
    "qa_review_agent":            "QA Review",
}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _save_docx(run_id: str, agent_name: str, output: str) -> None:
    """
    Convert agent Markdown output to DOCX and save in the run output directory.

    Searches for the run directory under OUTPUT_DIR (name contains run_id),
    falls back to OUTPUT_DIR itself.  Silently skips if python-docx is missing.
    """
    try:
        from utils.docx_writer import markdown_to_docx
    except ImportError:
        logger.warning("python-docx not installed – skipping DOCX export for %s", agent_name)
        return

    if not output.strip():
        return

    # Locate the run-specific output folder
    run_dir: Path = OUTPUT_DIR
    for d in OUTPUT_DIR.iterdir():
        if d.is_dir() and run_id in d.name:
            run_dir = d
            break

    title = _AGENT_TITLES.get(agent_name, agent_name.replace("_", " ").title())
    safe_agent = agent_name.replace("_", "-")
    out_path = run_dir / f"{safe_agent}_output.docx"

    try:
        saved = markdown_to_docx(content=output, title=title, out_path=out_path)
        logger.info("DOCX saved >> %s", saved)
    except Exception as exc:
        logger.warning("Could not save DOCX for %s: %s", agent_name, exc)


# ── Runs ─────────────────────────────────────────────────────────────────────

def upsert_run(
    run_id: str,
    project_name: str,
    project_type: str = "",
    priority: str = "",
    client_name: str | None = None,
    deadline: str | None = None,
    status: str = "queued",
) -> None:
    """Insert a new run or update its status/timestamp."""
    now = _now()
    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO runs (run_id, project_name, project_type, priority,
                              client_name, deadline, status, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(run_id) DO UPDATE SET
                status     = excluded.status,
                updated_at = excluded.updated_at
            """,
            (run_id, project_name, project_type, priority,
             client_name, deadline, status, now, now),
        )


def update_run_status(run_id: str, status: str) -> None:
    with get_db() as conn:
        conn.execute(
            "UPDATE runs SET status=?, updated_at=? WHERE run_id=?",
            (status, _now(), run_id),
        )


def get_run(run_id: str) -> dict[str, Any] | None:
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM runs WHERE run_id=?", (run_id,)
        ).fetchone()
    return dict(row) if row else None


def get_all_runs() -> list[dict[str, Any]]:
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM runs ORDER BY created_at DESC"
        ).fetchall()
    return [dict(r) for r in rows]


# ── Agent Outputs ─────────────────────────────────────────────────────────────

def save_agent_output(
    run_id: str,
    agent_name: str,
    status: str = "pending",
    output: str = "",
    tokens_in: int = 0,
    tokens_out: int = 0,
    tokens_total: int = 0,
    started_at: str | None = None,
    finished_at: str | None = None,
) -> None:
    """
    Upsert an agent output row (insert or update on run_id + agent_name).

    When status == 'completed' and output is non-empty, also writes a DOCX
    file to the run's output directory.
    """
    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO agent_outputs
                (run_id, agent_name, status, output,
                 tokens_in, tokens_out, tokens_total,
                 started_at, finished_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(run_id, agent_name) DO UPDATE SET
                status       = excluded.status,
                output       = CASE WHEN excluded.output != '' THEN excluded.output
                                    ELSE agent_outputs.output END,
                tokens_in    = excluded.tokens_in,
                tokens_out   = excluded.tokens_out,
                tokens_total = excluded.tokens_total,
                started_at   = COALESCE(agent_outputs.started_at, excluded.started_at),
                finished_at  = excluded.finished_at
            """,
            (run_id, agent_name, status, output,
             tokens_in, tokens_out, tokens_total,
             started_at or _now(), finished_at),
        )

    # Auto-export DOCX when the agent finishes
    if status == "completed" and output:
        _save_docx(run_id, agent_name, output)


def get_agent_outputs(run_id: str) -> list[dict[str, Any]]:
    """Return all agent rows for a given run, ordered by execution sequence."""
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM agent_outputs WHERE run_id=? ORDER BY id ASC",
            (run_id,),
        ).fetchall()
    return [dict(r) for r in rows]


def get_agent_output(run_id: str, agent_name: str) -> dict[str, Any] | None:
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM agent_outputs WHERE run_id=? AND agent_name=?",
            (run_id, agent_name),
        ).fetchone()
    return dict(row) if row else None


def get_completed_outputs(run_id: str) -> dict[str, str]:
    """
    Return a {agent_name: output_text} dict for every agent that
    completed successfully and has non-empty output.
    Used by doc_generator to assemble the master report.
    """
    with get_db() as conn:
        rows = conn.execute(
            """SELECT agent_name, output FROM agent_outputs
               WHERE run_id=? AND status='completed' AND output != ''
               ORDER BY id ASC""",
            (run_id,),
        ).fetchall()
    return {row["agent_name"]: row["output"] for row in rows}
