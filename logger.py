"""
utils/logger.py
---------------
Structured logging with Rich console output for clear agent activity tracking.
"""

from __future__ import annotations

import logging
import sys

from rich.console import Console
from rich.logging import RichHandler
from rich.theme import Theme

from config import LOG_LEVEL

# ──────────────────────────────────────────────
# Rich Console Setup
# ──────────────────────────────────────────────

MABA_THEME = Theme({
    "agent.planner":    "bold cyan",
    "agent.analyzer":   "bold magenta",
    "agent.decomposer": "bold yellow",
    "agent.executor":   "bold green",
    "agent.qa":         "bold blue",
    "agent.specialist": "bold white",
    "status.ok":        "bold green",
    "status.fail":      "bold red",
    "status.warn":      "bold yellow",
    "status.info":      "bold cyan",
})

console = Console(theme=MABA_THEME)


# ──────────────────────────────────────────────
# Root Logger Configuration
# ──────────────────────────────────────────────

def get_logger(name: str) -> logging.Logger:
    """
    Return a named logger configured with Rich handler.

    Args:
        name: Module or component name (e.g., 'agents.planner').

    Returns:
        Configured Logger instance.
    """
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
# Agent Activity Printer
# ──────────────────────────────────────────────

def log_agent_start(agent_name: str) -> None:
    console.print(f"\n[bold cyan]▶  {agent_name}[/bold cyan] — Starting...", highlight=False)


def log_agent_done(agent_name: str) -> None:
    console.print(f"[bold green]✓  {agent_name}[/bold green] — Completed\n", highlight=False)


def log_agent_error(agent_name: str, error: str) -> None:
    console.print(f"[bold red]✗  {agent_name}[/bold red] — FAILED: {error}\n", highlight=False)


def log_pipeline_banner(project_name: str) -> None:
    console.rule(f"[bold cyan] MABA System — {project_name} [/bold cyan]")
