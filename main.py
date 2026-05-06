"""
main.py
-------
MABA System — Entry Point

Usage:
    python main.py

    Or with a requirement file:
    python main.py --requirement path/to/requirement.txt

Environment:
    Set GOOGLE_API_KEY in .env before running.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Iterator

from langchain_core.messages import AIMessage, HumanMessage

from config import OUTPUT_DIR
from graph import build_maba_graph
from models import ClientRequirement, ProjectType, PriorityLevel
from utils import (
    console,
    get_logger,
    log_pipeline_banner,
    build_requirement_context,
    utc_now_str,
)

logger = get_logger(__name__)


# ──────────────────────────────────────────────
# CLI Argument Parser
# ──────────────────────────────────────────────

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="MABA System",
        description="AI Multi-Agent Business Analyst for IT/Software Projects",
    )
    parser.add_argument(
        "--requirement",
        type=Path,
        default=None,
        help="Path to a .txt file containing the client requirement (optional).",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        default=False,
        help="Enable LangGraph debug tracing.",
    )
    return parser.parse_args()


# ──────────────────────────────────────────────
# Interactive Requirement Collector
# ──────────────────────────────────────────────

def collect_requirement_interactive() -> ClientRequirement:
    """
    Interactively collect project requirement details from the user via CLI.

    Returns:
        Populated ClientRequirement instance.
    """
    console.print("\n[bold cyan]═══════════════════════════════════════════[/bold cyan]")
    console.print("[bold cyan]  MABA System — New Project Intake[/bold cyan]")
    console.print("[bold cyan]═══════════════════════════════════════════[/bold cyan]\n")

    project_name = console.input("[bold]Project Name[/bold]: ").strip()
    client_name  = console.input("[bold]Client Name[/bold] (optional): ").strip() or None
    deadline     = console.input("[bold]Deadline[/bold] (e.g., Q3 2026, optional): ").strip() or None

    console.print("\n[bold]Project Type[/bold]:")
    for i, pt in enumerate(ProjectType, start=1):
        console.print(f"  {i}. {pt.value}")
    pt_choice = int(console.input("Select (1-4): ").strip() or "1")
    project_type = list(ProjectType)[pt_choice - 1]

    console.print("\n[bold]Priority[/bold]:")
    for i, pl in enumerate(PriorityLevel, start=1):
        console.print(f"  {i}. {pl.value}")
    pl_choice = int(console.input("Select (1-4): ").strip() or "2")
    priority = list(PriorityLevel)[pl_choice - 1]

    console.print("\n[bold]Enter the full client requirement[/bold]")
    console.print("[dim](Paste your requirement below. Enter a blank line twice to finish.)[/dim]\n")

    lines: list[str] = []
    blank_count = 0
    while True:
        line = input()
        if line == "":
            blank_count += 1
            if blank_count >= 2:
                break
        else:
            blank_count = 0
        lines.append(line)

    requirement_text = "\n".join(lines).strip()

    additional_context = None
    if console.input("\n[bold]Add additional context?[/bold] (y/N): ").strip().lower() == "y":
        ctx_lines: list[str] = []
        blank_count = 0
        while True:
            line = input()
            if line == "":
                blank_count += 1
                if blank_count >= 2:
                    break
            else:
                blank_count = 0
            ctx_lines.append(line)
        additional_context = "\n".join(ctx_lines).strip() or None

    return ClientRequirement(
        project_name=project_name,
        project_type=project_type,
        priority=priority,
        requirement_text=requirement_text,
        additional_context=additional_context,
        client_name=client_name,
        deadline=deadline,
    )


def load_requirement_from_file(path: Path) -> str:
    """Load requirement text from a .txt file."""
    if not path.exists():
        logger.error("Requirement file not found: %s", path)
        sys.exit(1)
    return path.read_text(encoding="utf-8").strip()


# ──────────────────────────────────────────────
# Stream Output Printer
# ──────────────────────────────────────────────

def print_streamed_output(stream: Iterator) -> None:
    """Pretty-print streamed agent events to console."""
    console.print("\n[bold cyan]── Agent Output ──────────────────────[/bold cyan]\n")

    for chunk in stream:
        if isinstance(chunk, dict):
            # LangGraph state updates
            for key, value in chunk.items():
                if key == "messages" and isinstance(value, list):
                    for msg in value:
                        if isinstance(msg, AIMessage) and msg.content:
                            console.print(msg.content, markup=False)
        elif hasattr(chunk, "content"):
            console.print(chunk.content, markup=False)


# ──────────────────────────────────────────────
# Main Runner
# ──────────────────────────────────────────────

def run(requirement: ClientRequirement, debug: bool = False) -> None:
    """
    Run the full MABA pipeline for a given client requirement.

    Args:
        requirement: Populated ClientRequirement instance.
        debug: Enable debug tracing.
    """
    log_pipeline_banner(requirement.project_name)

    # ── Build context message for the executor agent ──
    context = build_requirement_context(
        requirement_text=requirement.requirement_text,
        metadata={
            "project_name":       requirement.project_name,
            "project_type":       requirement.project_type.value,
            "priority":           requirement.priority.value,
            "client_name":        requirement.client_name,
            "deadline":           requirement.deadline,
            "additional_context": requirement.additional_context,
        },
    )

    # ── Build graph ──
    graph = build_maba_graph(debug=debug)

    # ── Initial message to executor ──
    initial_message = HumanMessage(
        content=(
            f"New IT project requirement received at {utc_now_str()}.\n\n"
            f"{context}\n\n"
            "Please process this requirement through the full MABA pipeline following your execution protocol."
        )
    )

    console.print(f"\n[bold green]Starting MABA pipeline for:[/bold green] {requirement.project_name}")
    console.print(f"[dim]Outputs will be saved to: {OUTPUT_DIR}[/dim]\n")

    # ── Stream execution ──
    try:
        stream = graph.stream(
            {"messages": [initial_message]},
            stream_mode="values",
            config={"recursion_limit": 100},
        )
        print_streamed_output(stream)

    except Exception as exc:
        logger.exception("Pipeline failed with error: %s", exc)
        console.print(f"\n[bold red]Pipeline Error:[/bold red] {exc}")
        sys.exit(1)

    console.print(
        f"\n[bold green]✓ MABA Pipeline Complete![/bold green] "
        f"Check outputs at: [cyan]{OUTPUT_DIR}[/cyan]"
    )


# ──────────────────────────────────────────────
# Entry Point
# ──────────────────────────────────────────────

def main() -> None:
    args = parse_args()

    if args.requirement:
        # File mode: load requirement from file, use defaults for metadata
        req_text = load_requirement_from_file(args.requirement)
        requirement = ClientRequirement(
            project_name=args.requirement.stem.replace("_", " ").title(),
            project_type=ProjectType.NEW_BUILD,
            priority=PriorityLevel.HIGH,
            requirement_text=req_text,
        )
    else:
        # Interactive mode
        requirement = collect_requirement_interactive()

    run(requirement, debug=args.debug)


if __name__ == "__main__":
    main()
