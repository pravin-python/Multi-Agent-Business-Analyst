"""
graph/workflow.py
-----------------
Core MABA System workflow built with deepagents.create_deep_agent.

Architecture (15 specialist agents):
    ┌─────────────────────────────────────────────────────────────────────┐
    │                   Executor Agent (Main)                              │
    │           Model: Gemini 2.0 Flash (configurable via .env)           │
    │                                                                      │
    │  Step 1:  planner_agent                                              │
    │           → If confidence < 0.7: call request_clarification FIRST   │
    │  Step 2:  requirement_analyzer_agent                                 │
    │  Step 3:  task_decomposer_agent                                      │
    │  Step 4:  ─────────────── PARALLEL ─────────────────────────────    │
    │           documentation_agent   architecture_agent                   │
    │           research_agent        risk_agent                           │
    │           compliance_agent      user_journey_agent                   │
    │           database_schema_agent                                      │
    │  Step 5:  estimation_agent                                           │
    │  Step 6:  stakeholder_agent                                          │
    │  Step 7:  test_plan_agent                                            │
    │  Step 8:  qa_review_agent  (deliverable gate)                       │
    │  Step 9:  validator_agent  (SOP + estimation + policy gate) [NEW]   │
    └─────────────────────────────────────────────────────────────────────┘

Enhancements:
  - MemorySaver checkpointing: state is preserved in memory across steps;
    a failed run's state can be inspected without restarting from zero.
  - Multi-model config: set GEMINI_MODEL_POWERFUL for complex agents via .env.
  - Human-in-the-loop: executor calls request_clarification tool when needed.
"""

from __future__ import annotations

from deepagents import create_deep_agent
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph.state import CompiledStateGraph

from agents import ALL_SUBAGENTS
from config import GEMINI_MODEL, GOOGLE_API_KEY, ENABLE_CHECKPOINTING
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

⚠ IMPORTANT: If the planner output contains "CONFIDENCE_LOW — CLARIFICATION_REQUIRED":
  1. Call `task("request_clarification", questions=..., context=...)` IMMEDIATELY.
  2. Include the user's answers in all subsequent agent calls.
  3. Only then proceed to Step 2.

### Step 2 — Requirements Analysis
Call `task("requirement_analyzer_agent", ...)` with:
  - Original requirement
  - Planner agent output (vision, scope, objectives)
  - Any clarification answers received

### Step 3 — Task Decomposition
Call `task("task_decomposer_agent", ...)` with:
  - Analyzed requirements
  - Project type and scope

### Step 4 — Parallel Specialist Execution  ⚠️ CRITICAL
YOU MUST EMIT ALL 7 `task()` CALLS IN A SINGLE RESPONSE — **do NOT wait for one to finish before starting the next**.
Output all 7 tool calls simultaneously in one message. This is mandatory for parallel execution.

  - `task("documentation_agent", ...)`    — Generate BRD, FRD, SRS (Markdown + DOCX)
  - `task("architecture_agent", ...)`     — Tech stack & system design
  - `task("research_agent", ...)`         — Live feasibility research (uses web search)
  - `task("risk_agent", ...)`             — Risk register (Markdown + Excel)
  - `task("compliance_agent", ...)`       — GDPR / SOC2 / HIPAA / PCI-DSS analysis
  - `task("user_journey_agent", ...)`     — User personas & journey maps
  - `task("database_schema_agent", ...)`  — ERD & table definitions

⚠️ If you call them one-by-one sequentially you are violating this protocol.
    Issue all 7 `task()` calls in a SINGLE LLM turn before waiting for any results.

Wait for ALL SEVEN to complete before Step 5.

### Step 5 — Estimation
Call `task("estimation_agent", ...)` with architecture, task decomposition, and user journey outputs.
This agent also generates the Excel estimation workbook.

### Step 6 — Stakeholder Planning
Call `task("stakeholder_agent", ...)` with project context, risk, and estimation outputs.
This agent also generates the Excel RACI workbook.

### Step 7 — Test Planning
Call `task("test_plan_agent", ...)` with ALL functional requirements and architecture outputs.

### Step 8 — QA Review
Call `task("qa_review_agent", ...)` with ALL previous outputs.
Checks deliverable completeness, consistency, and traceability.

### Step 9 — Validation Gate (ALWAYS LAST — never skip)
Call `task("validator_agent", ...)` with ALL previous agent outputs.
Pass everything in the task description:
  - project_name, project_type
  - planner_output, requirements_output, task_decomposition_output
  - documentation_output, architecture_output, research_output
  - risk_output, compliance_output, user_journey_output, database_schema_output
  - estimation_output, stakeholder_output, test_plan_output, qa_review_output

The validator_agent will:
  ✓ Check SOP compliance for all 11 major agent outputs
  ✓ Validate hours estimation against ChromaDB baselines
  ✓ Verify tech stack, billing, and policy compliance
  ✓ Produce a scored Validation Report (0–100) saved as DOCX + Markdown

## Rules:
- NEVER skip steps. Steps 1 → 9 must ALL run.
- Pass rich context to each agent — include all relevant outputs from previous steps.
- If an agent reports a [BLOCKER], call request_clarification before continuing.
- After Step 9, present a clean summary to the user with:
  * Project name and run ID
  * QA score (from qa_review_agent) and status (APPROVED / NEEDS_REVISION)
  * Validation score (from validator_agent) and verdict (APPROVED / WARNING / REJECTED)
  * Complete list of generated deliverables with their file paths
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

    Uses create_deep_agent with:
    - Gemini 2.0 Flash (or configured model) as the LLM backbone
    - 14 specialist subagents
    - In-memory checkpointing (MemorySaver) for state persistence within a run
    - Human-in-the-loop via request_clarification tool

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

    kwargs: dict = dict(
        model=GEMINI_MODEL,
        system_prompt=EXECUTOR_SYSTEM_PROMPT,
        subagents=ALL_SUBAGENTS,
        name="MABA_Executor",
        debug=debug,
    )

    # Attach MemorySaver checkpointer when enabled
    if ENABLE_CHECKPOINTING:
        try:
            from langgraph.checkpoint.memory import MemorySaver
            kwargs["checkpointer"] = MemorySaver()
            logger.info("MemorySaver checkpointing enabled.")
        except Exception as e:
            logger.warning("Could not enable checkpointing: %s", e)

    graph = create_deep_agent(**kwargs)

    logger.info("MABA graph compiled successfully with %d agents.", len(ALL_SUBAGENTS))
    return graph
