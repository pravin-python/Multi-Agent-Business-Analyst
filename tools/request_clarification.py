"""
tools/request_clarification.py
--------------------------------
Human-in-the-loop tool. When the planner confidence score is below 0.7
or an agent hits a BLOCKER, the executor calls this tool to pause execution
and ask the user for clarification via stdin.
"""

from __future__ import annotations

from pydantic import BaseModel, Field
from langchain_core.tools import tool
from utils.logger import console


class RequestClarificationInput(BaseModel):
    questions: str = Field(
        ...,
        description=(
            "Numbered list of clarification questions that need client/user response "
            "before the pipeline can continue. Each question on its own line."
        ),
    )
    context: str = Field(
        ...,
        description="Brief explanation of WHY clarification is needed (e.g., low confidence, BLOCKER found).",
    )


@tool("request_clarification", args_schema=RequestClarificationInput)
def request_clarification(questions: str, context: str) -> str:
    """
    Pause the pipeline and ask the user for clarification on ambiguous requirements.
    This implements human-in-the-loop: execution resumes once the user provides answers.

    Use this when:
    - Planner confidence score < 0.7
    - A requirement has been marked [BLOCKER]
    - An agent cannot proceed without additional information

    Args:
        questions: Clarification questions (one per line).
        context: Reason why clarification is needed.

    Returns:
        The user's answers as a string to include in subsequent agent calls.
    """
    console.print("\n")
    console.rule("[bold yellow]⚠  CLARIFICATION REQUIRED[/bold yellow]")
    console.print(f"\n[bold yellow]Reason:[/bold yellow] {context}\n")
    console.print("[bold]The following questions need your input before the pipeline can continue:[/bold]\n")

    for line in questions.strip().splitlines():
        if line.strip():
            console.print(f"  [cyan]→[/cyan] {line.strip()}")

    console.print(
        "\n[dim]Please provide your answers below. "
        "Enter a blank line twice when done.[/dim]\n"
    )

    lines: list[str] = []
    blank_count = 0
    while True:
        try:
            line = input("  > ")
        except EOFError:
            break
        if line == "":
            blank_count += 1
            if blank_count >= 2:
                break
        else:
            blank_count = 0
        lines.append(line)

    answers = "\n".join(lines).strip()

    console.rule("[bold cyan] Resuming Pipeline [/bold cyan]")
    console.print("")

    if not answers:
        return "No clarification provided by user. Proceeding with best-effort assumptions."

    return f"User clarification received:\n\n{answers}"
