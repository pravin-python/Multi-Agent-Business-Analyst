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

import os
import json
from datetime import datetime
from pathlib import Path
from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.outputs import LLMResult

from config import LOG_LEVEL

# ──────────────────────────────────────────────
# Directory Setup
# ──────────────────────────────────────────────

LOGS_DIR = Path(__file__).parent.parent / "logs"
LOGS_DIR.mkdir(exist_ok=True)

APP_LOG_FILE = LOGS_DIR / "maba_system.log"
TOKEN_LOG_FILE = LOGS_DIR / "tokens.log"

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
    "validator_agent",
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
    "validator_agent":            "Validator (SOP + Policy)",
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
    """Return a named logger configured with Rich handler and File handler."""
    file_handler = logging.FileHandler(APP_LOG_FILE, encoding='utf-8')
    file_handler.setFormatter(logging.Formatter("[%(asctime)s] %(levelname)s [%(name)s]: %(message)s"))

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
            ),
            file_handler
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

# ──────────────────────────────────────────────
# Token Tracking
# ──────────────────────────────────────────────

def log_token_usage(component: str, input_tokens: int, output_tokens: int, total_tokens: int) -> None:
    """Log token usage to a dedicated JSON Lines file."""
    record = {
        "timestamp": datetime.now().isoformat(),
        "component": component,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": total_tokens
    }
    with open(TOKEN_LOG_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")

class TokenTrackingCallbackHandler(BaseCallbackHandler):
    """
    LangChain callback that correctly attributes each LLM call to the
    specific sub-agent that triggered it.

    Strategy:
      1. on_chain_start  — when a new chain/node starts, record its name in
                           _run_to_agent if the name matches a known MABA agent.
      2. on_llm_start    — when an LLM call starts, inherit the agent name from
                           its parent chain via the parent_run_id hierarchy.
      3. on_llm_end      — look up the agent name for this run_id and log tokens.
    """

    def __init__(self, component_name: str = "MABA_Executor") -> None:
        self.component_name = component_name
        # run_id (str) → agent_name (str)
        self._run_to_agent: dict[str, str] = {}

    # ------------------------------------------------------------------
    # Chain lifecycle — capture node / agent name when a chain starts
    # ------------------------------------------------------------------
    def on_chain_start(
        self,
        serialized: dict,
        inputs: dict,
        *,
        run_id,
        parent_run_id=None,
        tags: list | None = None,
        metadata: dict | None = None,
        run_type: str | None = None,
        name: str | None = None,
        **kwargs,
    ) -> None:
        run_str = str(run_id)
        parent_str = str(parent_run_id) if parent_run_id else ""

        # 1) Check the chain's explicit name first (deepagents sets this to the subagent name)
        if name and (name in AGENT_ORDER or name.endswith("_agent")):
            self._run_to_agent[run_str] = name
            return

        # 2) Check tags for a known agent name
        for tag in (tags or []):
            if tag in AGENT_ORDER or tag.endswith("_agent"):
                self._run_to_agent[run_str] = tag
                return

        # 3) Inherit from parent chain
        if parent_str and parent_str in self._run_to_agent:
            self._run_to_agent[run_str] = self._run_to_agent[parent_str]

    # ------------------------------------------------------------------
    # LLM lifecycle — inherit agent name from the parent chain
    # ------------------------------------------------------------------
    def on_llm_start(
        self,
        serialized: dict,
        prompts: list,
        *,
        run_id,
        parent_run_id=None,
        tags: list | None = None,
        metadata: dict | None = None,
        **kwargs,
    ) -> None:
        run_str    = str(run_id)
        parent_str = str(parent_run_id) if parent_run_id else ""

        # Check tags first
        for tag in (tags or []):
            if tag in AGENT_ORDER or tag.endswith("_agent"):
                self._run_to_agent[run_str] = tag
                return

        # Inherit from parent chain
        if parent_str and parent_str in self._run_to_agent:
            self._run_to_agent[run_str] = self._run_to_agent[parent_str]

    # ------------------------------------------------------------------
    # LLM end — look up agent and log tokens
    # ------------------------------------------------------------------
    def on_llm_end(self, response: LLMResult, *, run_id, parent_run_id=None, **kwargs) -> None:
        run_str    = str(run_id)
        parent_str = str(parent_run_id) if parent_run_id else ""

        # Resolve agent name: own run → parent run → default
        actual_component = (
            self._run_to_agent.get(run_str)
            or self._run_to_agent.get(parent_str)
            or self.component_name
        )

        prompt_tokens = completion_tokens = total_tokens = 0

        # Standard LangChain llm_output usage dict
        if response.llm_output and "token_usage" in response.llm_output:
            usage = response.llm_output["token_usage"]
            prompt_tokens     = usage.get("prompt_tokens", 0)
            completion_tokens = usage.get("completion_tokens", 0)
            total_tokens      = usage.get("total_tokens", 0)

        # Fallback: Gemini / OpenAI ChatModel usage_metadata on the message
        elif response.generations:
            try:
                gen = response.generations[0][0]
                message = getattr(gen, "message", None)
                if message and hasattr(message, "usage_metadata") and message.usage_metadata:
                    usage             = message.usage_metadata
                    prompt_tokens     = usage.get("input_tokens", 0)
                    completion_tokens = usage.get("output_tokens", 0)
                    total_tokens      = usage.get("total_tokens", 0)
            except (IndexError, AttributeError):
                pass

        if total_tokens > 0:
            log_token_usage(actual_component, prompt_tokens, completion_tokens, total_tokens)
            console.print(
                f"[dim cyan]Tokens ({actual_component}) | "
                f"In: {prompt_tokens} | Out: {completion_tokens} | Total: {total_tokens}[/dim cyan]"
            )

    def on_chain_end(self, outputs: dict, *, run_id, **kwargs) -> None:
        """Clean up mapping when a chain finishes to keep memory bounded."""
        self._run_to_agent.pop(str(run_id), None)

    def on_llm_error(self, error: Exception, *, run_id, **kwargs) -> None:
        self._run_to_agent.pop(str(run_id), None)



