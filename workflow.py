"""
graph/workflow.py
-----------------
Core MABA System workflow built with deepagents.create_deep_agent.

Architecture:
    ┌─────────────────────────────────────────────────────────┐
    │                   Executor Agent (Main)                  │
    │           Model: Gemini 2.0 Flash via LangGraph          │
    │                                                          │
    │  Orchestrates ──► SubAgents (via task() tool):           │
    │                                                          │
    │  Step 1: planner_agent                                   │
    │  Step 2: requirement_analyzer_agent                      │
    │  Step 3: task_decomposer_agent                           │
    │  Step 4: documentation_agent   ─────────┐               │
    │          architecture_agent  ───────────┤ PARALLEL       │
    │          research_agent      ───────────┤               │
    │          risk_agent          ───────────┤               │
    │  Step 5: estimation_agent  ─────────────┘               │
    │  Step 6: stakeholder_agent                               │
    │  Step 7: qa_review_agent                                 │
    └─────────────────────────────────────────────────────────┘

The compiled graph is a LangGraph CompiledStateGraph ready for .invoke() / .stream().
"""

from __future__ import annotations

from deepagents import create_deep_agent
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph.state import CompiledStateGraph

from agents import ALL_SUBAGENTS
from config import GEMINI_MODEL, GOOGLE_API_KEY
from utils import get_logger

logger = get_logger(__name__)


# ──────────────────────────────────────────────
# Executor System Prompt
# ──────────────────────────────────────────────

EXECUTOR_SYSTEM_PROMPT = """You are the MABA (Multi-Agent Business Analyst) Executor — the master orchestrator.

## Your Mission:
Process any IT/Software project requirement end-to-end by intelligently delegating 
to specialist agents in the correct order.

## Execution Protocol:

### Step 1 — Planning (ALWAYS FIRST)
Call `task("planner_agent", ...)` with the full client requirement.
Wait for completion before proceeding.

### Step 2 — Requirements Analysis
Call `task("requirement_analyzer_agent", ...)` with:
  - Original requirement
  - Planner agent output (vision, scope, objectives)

### Step 3 — Task Decomposition
Call `task("task_decomposer_agent", ...)` with:
  - Analyzed requirements
  - Project type and scope

### Step 4 — Parallel Specialist Execution
Launch these agents SIMULTANEOUSLY (use parallel task calls):
  - `task("documentation_agent", ...)` — Generate BRD, FRD, SRS
  - `task("architecture_agent", ...)` — Tech stack & system design
  - `task("research_agent", ...)` — Feasibility analysis
  - `task("risk_agent", ...)` — Risk assessment

Wait for ALL four to complete before Step 5.

### Step 5 — Estimation (needs architecture output)
Call `task("estimation_agent", ...)` with architecture and task decomposition outputs.

### Step 6 — Stakeholder Planning
Call `task("stakeholder_agent", ...)` with project context and risk outputs.

### Step 7 — QA Review (ALWAYS LAST)
Call `task("qa_review_agent", ...)` with ALL previous outputs.
This is the final gate that validates everything and saves the master report.

## Rules:
- NEVER skip steps. Always follow the sequence above.
- Pass rich context to each agent — include all relevant outputs from previous steps.
- If an agent reports a BLOCKER, pause and ask the user for clarification before continuing.
- After Step 7, present a clean summary to the user with:
  * Project name
  * QA score
  * List of generated deliverables
  * Any open questions requiring client response
- Always be professional and structured in your responses.
"""


# ──────────────────────────────────────────────
# Graph Factory
# ──────────────────────────────────────────────

def build_maba_graph(
    *,
    debug: bool = False,
) -> CompiledStateGraph:
    """
    Build and return the compiled MABA LangGraph workflow.

    Uses create_deep_agent from deepagents with:
    - Gemini 2.0 Flash as the LLM backbone
    - 10 specialist subagents
    - Custom executor system prompt

    Args:
        debug: If True, enables LangGraph debug tracing.

    Returns:
        CompiledStateGraph ready for .invoke() or .stream().

    Raises:
        ValueError: If GOOGLE_API_KEY is not set.
    """
    if not GOOGLE_API_KEY:
        raise ValueError(
            "GOOGLE_API_KEY is not set. "
            "Add it to your .env file: GOOGLE_API_KEY=your_key_here"
        )

    logger.info("Initializing MABA graph with model: %s", GEMINI_MODEL)
    logger.info("Loading %d specialist subagents...", len(ALL_SUBAGENTS))

    graph = create_deep_agent(
        model=GEMINI_MODEL,
        system_prompt=EXECUTOR_SYSTEM_PROMPT,
        subagents=ALL_SUBAGENTS,
        name="MABA_Executor",
        debug=debug,
    )

    logger.info("MABA graph compiled successfully.")
    return graph
