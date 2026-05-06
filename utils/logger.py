"""
utils/logger.py
---------------
Structured logging with Rich console output for clear agent activity tracking.
"""

from __future__ import annotations

import logging
import sys
from typing import Optional

from rich.console import Console
from rich.logging import RichHandler
from rich.table import Table
from rich.live import Live
from rich.theme import Theme
from rich.panel import Panel
from rich.text import Text

from config import LOG_LEVEL

# ──────────────────────────────────────────────
# Rich Console Setup
# ──────────────────────────────────────────────

MABA_THEME = Theme({
    "agent.planner":      "bold cyan",
    "agent.analyzer":     "bold magenta",
    "agent.decomposer":   "bold yellow",
    "agent.executor":     "bold green",
    "agent.qa":           "bold blue",
    "agent.specialist":   "bold white",
    "agent.compliance":   "bold red",
    "agent.journey":      "bold bright_magenta",
    "agent.db":           "bold bright_cyan",
    "agent.test":         "bold bright_yellow",
    "status.ok":          "bold green",
    "status.fail":        "bold red",
    "status.warn":        "bold yellow",
    "status.info":        "bold cyan",
    "status.pending":     "dim white",
    "status.running":     "bold bright_blue",
})

console = Console(theme=MABA_THEME)


# ──────────────────────────────────────────────
# Agent Progress Tracker
# ──────────────────────────────────────────────

AGENT_ORDER = [
    "planner_agent",
    "requirement_analyzer_agent",
    "task_decomposer_agent",
    "documentation_agent",
    "architecture_agent",
    "research_agent",
    "risk_agent",
    "compliance_agent",
    "user_journey_agent",
    "database_schema_agent",
    "estimation_agent",
    "stakeholder_agent",
    "test_plan_agent",
    "qa_review_agent",
]

AGENT_LABELS = {
    "planner_agent":              "Planner",
    "requirement_analyzer_agent": "Requirements Analyzer",
    "task_decomposer_agent":      "Task Decomposer",
    "documentation_agent":        "Documentation (BRD/FRD/SRS)",
    "architecture_agent":         "Architecture",
    "research_agent":             "Research & Feasibility",
    "risk_agent":                 "Risk Assessment",
    "compliance_agent":           "Compliance (GDPR/SOC2)",
    "user_journey_agent":         "User Journey & Personas",
    "database_schema_agent":      "Database Schema",
    "estimation_agent":           "Estimation & Roadmap",
    "stakeholder_agent":          "Stakeholder & RACI",
    "test_plan_agent":            "Test Plan",
    "qa_review_agent":            "QA Review (Final Gate)",
}


class PipelineProgressTracker:
    """Tracks and renders agent pipeline progress as a Rich table."""

    STATUS_ICONS = {
        "pending":   "○  Pending",
        "running":   "▶  Running...",
        "completed": "✓  Done",
        "failed":    "✗  Failed",
    }

    STATUS_STYLES = {
        "pending":   "status.pending",
        "running":   "status.running",
        "completed": "status.ok",
        "failed":    "status.fail",
    }

    def __init__(self) -> None:
        self._states: dict[str, str] = {a: "pending" for a in AGENT_ORDER}

    def set(self, agent: str, state: str) -> None:
        if agent in self._states:
            self._states[agent] = state

    def build_table(self) -> Table:
        table = Table(
            title="[bold cyan]MABA Pipeline Progress[/bold cyan]",
            show_header=True,
            header_style="bold white",
            border_style="cyan",
            expand=False,
        )
        table.add_column("#", style="dim", width=3)
        table.add_column("Agent", min_width=30)
        table.add_column("Status", min_width=16)

        for i, agent in enumerate(AGENT_ORDER, start=1):
            state = self._states.get(agent, "pending")
            label = AGENT_LABELS.get(agent, agent)
            status_text = self.STATUS_ICONS.get(state, state)
            style = self.STATUS_STYLES.get(state, "")
            table.add_row(str(i), label, f"[{style}]{status_text}[/{style}]")
        return table


# ──────────────────────────────────────────────
# Root Logger Configuration
# ──────────────────────────────────────────────

def get_logger(name: str) -> logging.Logger:
    """Return a named logger configured with Rich handler."""
    logging.basicConfig(
        level=getattr(logging, LOG_LEVEL.upper(), logging.INFO),
        format="%(message)s",
        datefmt="[%X]",
        handlers=[
            RichHandler(
                console=console,
                rich_tracebacks=True,
                show_path=False,
                markup=True,
            )
        ],
        force=True,
    )
    return logging.getLogger(name)


# ──────────────────────────────────────────────
# Agent Activity Printers
# ──────────────────────────────────────────────

def log_agent_start(agent_name: str) -> None:
    console.print(f"\n[bold cyan]▶  {agent_name}[/bold cyan] — Starting...", highlight=False)


def log_agent_done(agent_name: str) -> None:
    console.print(f"[bold green]✓  {agent_name}[/bold green] — Completed\n", highlight=False)


def log_agent_error(agent_name: str, error: str) -> None:
    console.print(f"[bold red]✗  {agent_name}[/bold red] — FAILED: {error}\n", highlight=False)


def log_pipeline_banner(project_name: str) -> None:
    console.rule(f"[bold cyan] MABA System — {project_name} [/bold cyan]")
