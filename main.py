"""
main.py
-------
MABA System — Entry Point

Usage:
    python main.py
    python main.py --requirement path/to/requirement.txt
    python main.py --debug

Environment:
    Set GOOGLE_API_KEY in .env before running.
    Optional: GEMINI_MODEL, GEMINI_MODEL_POWERFUL, TAVILY_API_KEY, ENABLE_CHECKPOINTING
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path
from typing import AsyncIterator

from langchain_core.messages import AIMessage, HumanMessage
from rich.live import Live
from rich.columns import Columns
from rich.panel import Panel

# ── Windows UTF-8 fix ─────────────────────────────────────────────────────────
# Prevents 'charmap' UnicodeEncodeError when Rich prints unicode symbols (✓, →)
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from config import OUTPUT_DIR
from graph import build_maba_graph
from models import ClientRequirement, ProjectType, PriorityLevel
from utils import (
    console,
    get_logger,
    log_pipeline_banner,
    build_requirement_context,
    utc_now_str,
    make_run_dir,
    get_run_dir,
)
from utils.logger import PipelineProgressTracker, AGENT_ORDER, TokenTrackingCallbackHandler
from db import init_db, upsert_run, save_agent_output, update_run_status

logger = get_logger(__name__)

# Initialise DB tables on import (idempotent)
init_db()

# Map subagent_type values → canonical agent names for progress tracking.
# Keys include both the exact SubAgent.name (primary lookup) and short
# substrings (fallback in case the LLM abbreviates the name).
_AGENT_KEYWORDS: dict[str, str] = {
    # ── Exact subagent_type names (deepagents TaskToolSchema.subagent_type) ──
    "planner_agent":              "planner_agent",
    "requirement_analyzer_agent": "requirement_analyzer_agent",
    "task_decomposer_agent":      "task_decomposer_agent",
    "documentation_agent":        "documentation_agent",
    "architecture_agent":         "architecture_agent",
    "research_agent":             "research_agent",
    "risk_agent":                 "risk_agent",
    "compliance_agent":           "compliance_agent",
    "user_journey_agent":         "user_journey_agent",
    "database_schema_agent":      "database_schema_agent",
    "estimation_agent":           "estimation_agent",
    "stakeholder_agent":          "stakeholder_agent",
    "test_plan_agent":            "test_plan_agent",
    "qa_review_agent":            "qa_review_agent",
    "validator_agent":            "validator_agent",
    # ── Substring fallbacks (robustness if LLM abbreviates) ──────────────────
    "requirement_analyzer":       "requirement_analyzer_agent",
    "task_decomposer":            "task_decomposer_agent",
    "validator":                  "validator_agent",
}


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
        help="Path to a .txt file containing the client requirement.",
    )
    parser.add_argument(
        "--text",
        type=str,
        default=None,
        help="Directly provide the requirement text via CLI.",
    )
    parser.add_argument(
        "--name",
        type=str,
        default=None,
        help="Project Name.",
    )
    parser.add_argument(
        "--type",
        type=str,
        choices=[t.value for t in ProjectType],
        default=None,
        help="Project Type.",
    )
    parser.add_argument(
        "--priority",
        type=str,
        choices=[p.value for p in PriorityLevel],
        default=None,
        help="Priority Level.",
    )
    parser.add_argument(
        "--client",
        type=str,
        default=None,
        help="Client Name (optional).",
    )
    parser.add_argument(
        "--deadline",
        type=str,
        default=None,
        help="Deadline (optional).",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        default=False,
        help="Enable LangGraph debug tracing.",
    )
    parser.add_argument(
        "--no-versioning",
        action="store_true",
        default=False,
        help="Disable per-run output subdirectory.",
    )
    return parser.parse_args()


# ──────────────────────────────────────────────
# Interactive Requirement Collector
# ──────────────────────────────────────────────

def collect_requirement_interactive() -> ClientRequirement:
    """Interactively collect project requirement details from the user via CLI."""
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
# Progress-aware Stream Printer
# ──────────────────────────────────────────────

async def print_streamed_output(
    stream: AsyncIterator,
    tracker: PipelineProgressTracker,
    run_id: str = "",
) -> None:
    """Pretty-print streamed agent events, update progress tracker, and persist to SQLite."""
    output_lines: list[str] = []
    processed_ids = set()

    # Per-agent output buffer so we can save the full text on completion
    _agent_buffer: dict[str, list[str]] = {a: [] for a in _AGENT_KEYWORDS.values()}
    _agent_started_at: dict[str, str] = {}
    # Map tool call id → agent name so ToolMessage completion is reliable
    _active_tool_calls: dict[str, str] = {}

    with Live(tracker.build_table(), console=console, refresh_per_second=4) as live:
        async for chunk in stream:
            messages = []
            if isinstance(chunk, dict):
                for key, value in chunk.items():
                    if key == "messages" and isinstance(value, list):
                        messages = value
            elif hasattr(chunk, "messages"):
                messages = chunk.messages

            for msg in messages:
                if msg.id in processed_ids:
                    continue
                processed_ids.add(msg.id)

                content = ""
                if msg.content:
                    content = str(msg.content)

                if content:
                    output_lines.append(content)

                # Track Tool Calls (Agent Starting)
                if getattr(msg, "tool_calls", None):
                    for tc in msg.tool_calls:
                        if tc.get("name") != "task":
                            continue
                        tc_id = str(tc.get("id") or "")
                        args_dict = tc.get("args", {}) or {}
                        # deepagents TaskToolSchema uses "subagent_type", not "agent_name"
                        agent = str(
                            args_dict.get("subagent_type", "") or args_dict.get("agent_name", "")
                        ).lower()
                        if not agent:
                            continue
                        # Direct lookup first (subagent_type IS the canonical name)
                        matched_name = _AGENT_KEYWORDS.get(agent, "")
                        if not matched_name:
                            for keyword, kw_name in _AGENT_KEYWORDS.items():
                                if keyword in agent:
                                    matched_name = kw_name
                                    break
                        if matched_name:
                            tracker.set(matched_name, "running")
                            output_lines.append(f"▶️ [System] Delegating task to: {matched_name}...")
                            if tc_id:
                                _active_tool_calls[tc_id] = matched_name
                            if run_id and matched_name not in _agent_started_at:
                                _agent_started_at[matched_name] = __import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat()
                                save_agent_output(
                                    run_id=run_id,
                                    agent_name=matched_name,
                                    status="running",
                                    started_at=_agent_started_at[matched_name],
                                )

                # Track Tool Messages (Agent Completed) — capture the actual output text
                # deepagents ToolMessages do NOT set name="task"; match only by tool_call_id
                if msg.__class__.__name__ == "ToolMessage":
                    tc_content = str(msg.content) if msg.content is not None else ""
                    tc_id = str(getattr(msg, "tool_call_id", "") or "")
                    agent_name = _active_tool_calls.get(tc_id, "")
                    if agent_name:
                        _agent_buffer[agent_name].append(tc_content)
                        tracker.set(agent_name, "completed")
                        output_lines.append(f"✅ [System] Received output from: {agent_name}.")
                        if run_id:
                            full_output = "\n".join(_agent_buffer[agent_name]).strip()
                            save_agent_output(
                                run_id=run_id,
                                agent_name=agent_name,
                                status="completed",
                                output=full_output,
                                started_at=_agent_started_at.get(agent_name),
                                finished_at=__import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat(),
                            )

            live.update(tracker.build_table())

    # Print collected output after live display ends
    console.print("\n[bold cyan]── Agent Output ──────────────────────[/bold cyan]\n")
    for line in output_lines:
        console.print(line, markup=False)


# ──────────────────────────────────────────────
# Main Runner
# ──────────────────────────────────────────────

async def run(
    requirement: ClientRequirement,
    debug: bool = False,
    versioning: bool = True,
) -> None:
    """
    Run the full MABA pipeline for a given client requirement.

    Args:
        requirement: Populated ClientRequirement instance.
        debug: Enable debug tracing.
        versioning: Create a versioned output subdirectory for this run.
    """
    import uuid
    log_pipeline_banner(requirement.project_name)

    # ── Generate a stable short run ID (same format as API) ──────────────────
    run_id = f"run_{uuid.uuid4().hex[:8]}"

    # ── Set up run-scoped output directory ────────────────────────────────────
    # Pass run_id so the directory name embeds it (e.g. run_abc12345_myproject_20240101_120000).
    # This allows _find_run_dir(run_id) in doc_generator and crud._save_docx to
    # locate the folder reliably.
    if versioning:
        run_dir = make_run_dir(requirement.project_name, run_id=run_id)
    else:
        from utils import set_run_dir
        set_run_dir(OUTPUT_DIR)
        run_dir = OUTPUT_DIR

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
            "run_id":             run_id,
        },
    )

    # ── Build graph ──
    graph = build_maba_graph(debug=debug)

    # ── Initial message to executor ──
    initial_message = HumanMessage(
        content=(
            f"New IT project requirement received at {utc_now_str()}.\n"
            f"Run ID: {run_id}\n\n"
            f"{context}\n\n"
            "Please process this requirement through the full MABA pipeline following your execution protocol."
        )
    )

    console.print(f"\n[bold green]Starting MABA pipeline for:[/bold green] {requirement.project_name}")
    console.print(f"[bold green]Run ID:[/bold green] {run_id}")
    console.print(f"[dim]Outputs will be saved to: {run_dir}[/dim]\n")

    # ── Upsert run in SQLite ──
    upsert_run(
        run_id=run_id,
        project_name=requirement.project_name,
        project_type=requirement.project_type.value,
        priority=requirement.priority.value,
        client_name=requirement.client_name,
        deadline=requirement.deadline,
        status="running",
    )

    tracker = PipelineProgressTracker()

    try:
        stream_kwargs: dict = {
            "input": {"messages": [initial_message]},
            "stream_mode": "values",
            "config": {
                "configurable": {"thread_id": run_id},
                "recursion_limit": 150,
                "callbacks": [TokenTrackingCallbackHandler("MABA_Executor")]
            },
        }
        stream = graph.astream(**stream_kwargs)
        await print_streamed_output(stream, tracker, run_id=run_id)
        update_run_status(run_id, "completed")

        # ── Generate master report ──────────────────────────────────────────
        try:
            from utils.doc_generator import generate_master_docs
            doc_paths = generate_master_docs(run_id)
            console.print(f"\n[bold green]Master report saved:[/bold green]")
            if doc_paths.get("markdown"):
                console.print(f"  [cyan]→[/cyan] {doc_paths['markdown'].name}")
            if doc_paths.get("docx"):
                console.print(f"  [cyan]→[/cyan] {doc_paths['docx'].name}")
        except Exception as doc_exc:
            logger.warning("Could not generate master docs: %s", doc_exc)
            console.print(f"[yellow]⚠ Master report generation skipped: {doc_exc}[/yellow]")

    except Exception as exc:
        logger.exception("Pipeline failed with error: %s", exc)
        console.print(f"\n[bold red]Pipeline Error:[/bold red] {exc}")
        console.print("[dim]Tip: ensure GOOGLE_API_KEY is set in your .env and you run from the ba_agent folder.[/dim]")
        update_run_status(run_id, "failed")
        sys.exit(1)

    console.print(
        f"\n[bold green]✓ MABA Pipeline Complete![/bold green] "
        f"Check outputs at: [cyan]{run_dir}[/cyan]"
    )

    # ── Print deliverables summary ──
    generated = list(run_dir.iterdir()) if run_dir.exists() else []
    if generated:
        console.print("\n[bold]Generated Deliverables:[/bold]")
        for f in sorted(generated):
            console.print(f"  [cyan]→[/cyan] {f.name}")


# ──────────────────────────────────────────────
# Entry Point
# ──────────────────────────────────────────────

def main() -> None:
    args = parse_args()

    # 1. Determine Requirement Text
    req_text = None
    if args.text:
        req_text = args.text
    elif args.requirement:
        req_text = load_requirement_from_file(args.requirement)

    # 2. Determine if we have enough info for Non-Interactive Mode
    # We need at least a Project Name and some Requirement Text
    if args.name and req_text:
        # Resolve Enums from strings
        p_type = ProjectType.NEW_BUILD
        if args.type:
            p_type = next((t for t in ProjectType if t.value == args.type), ProjectType.NEW_BUILD)
        
        p_priority = PriorityLevel.HIGH
        if args.priority:
            p_priority = next((p for p in PriorityLevel if p.value == args.priority), PriorityLevel.HIGH)

        requirement = ClientRequirement(
            project_name=args.name,
            project_type=p_type,
            priority=p_priority,
            requirement_text=req_text,
            client_name=args.client,
            deadline=args.deadline
        )
        console.print("[bold green]Running in Non-Interactive Mode (Flags Detected)[/bold green]")
    else:
        # Fallback to Interactive Mode if key info is missing
        if (args.name or req_text) and not (args.name and req_text):
            console.print("[yellow]Partial flags detected, but both --name and requirement (--text or --requirement) are needed for automated mode.[/yellow]")
            console.print("[dim]Falling back to interactive collection...\n[/dim]")
        
        requirement = collect_requirement_interactive()

    # 3. Execute
    asyncio.run(run(requirement, debug=args.debug, versioning=not args.no_versioning))


if __name__ == "__main__":
    main()
