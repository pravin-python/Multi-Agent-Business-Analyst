"""
api.py  (updated)
-----------------
Real-time agent status updates via direct graph streaming.
"""

from __future__ import annotations

import datetime
import sys
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Optional

# ── Windows UTF-8 fix ─────────────────────────────────────────────────────────
# Prevents 'charmap' UnicodeEncodeError when Rich prints unicode symbols (✓, →)
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

try:
    from fastapi import FastAPI, BackgroundTasks, HTTPException, UploadFile, File
    from fastapi.middleware.cors import CORSMiddleware
    from fastapi.responses import FileResponse, JSONResponse
    from pydantic import BaseModel as APIBaseModel
except ImportError:
    raise ImportError("FastAPI not installed. Run: pip install fastapi uvicorn python-multipart")

from config import OUTPUT_DIR
from models import ClientRequirement, ProjectType, PriorityLevel
from utils import get_logger, log_pipeline_banner, build_requirement_context, utc_now_str, make_run_dir
from utils.logger import TokenTrackingCallbackHandler
from langchain_core.messages import HumanMessage
from graph import build_maba_graph
from db import init_db, upsert_run, get_all_runs, get_run, get_agent_outputs, get_agent_output, save_agent_output, update_run_status

logger = get_logger(__name__)

# Initialise DB tables (idempotent)
init_db()

app = FastAPI(
    title="MABA System API",
    description="Multi-Agent Business Analyst — REST API for IT project analysis",
    version="2.0.0",
)

# ── CORS (allow React dev server) ────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Thread pool for running blocking pipeline calls in background
_executor = ThreadPoolExecutor(max_workers=3)

# In-memory job status tracker
_jobs: dict[str, dict] = {}  # run_id → {status, logs, agents}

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

PARALLEL_AGENTS = {
    "documentation_agent",
    "architecture_agent",
    "research_agent",
    "risk_agent",
    "compliance_agent",
    "user_journey_agent",
    "database_schema_agent",
}

# Map subagent_type values → canonical agent names.
# Keys include both exact SubAgent.name (primary lookup) and short substrings (fallback).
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


# ── Request / Response Models ────────────────────────────────────────────────

class AnalyzeRequest(APIBaseModel):
    project_name: str
    requirement_text: str
    project_type: str = "new_build"
    priority: str = "high"
    client_name: Optional[str] = None
    deadline: Optional[str] = None
    additional_context: Optional[str] = None


class AnalyzeResponse(APIBaseModel):
    run_id: str
    status: str
    message: str
    output_directory: str


class StatusResponse(APIBaseModel):
    run_id: str
    status: str
    logs: list[str]
    agents: dict[str, dict]
    deliverables: list[str]
    total_tokens: int


# ── Helpers ──────────────────────────────────────────────────────────────────

def _set_agent_status(run_id: str, agent_name: str, status: str) -> None:
    """Thread-safe helper to update a single agent's status in _jobs."""
    if run_id in _jobs and agent_name in _jobs[run_id]["agents"]:
        _jobs[run_id]["agents"][agent_name]["status"] = status


def _get_agent_status(run_id: str, agent_name: str) -> str:
    """Return current agent status from in-memory job tracker."""
    try:
        return str(_jobs.get(run_id, {}).get("agents", {}).get(agent_name, {}).get("status", "pending"))
    except Exception:
        return "pending"


def _add_log(run_id: str, msg: str) -> None:
    """Append a log line to the in-memory job tracker."""
    if run_id in _jobs:
        _jobs[run_id]["logs"].append(msg)


# ── Background Runner ────────────────────────────────────────────────────────

async def _run_pipeline_async(requirement: ClientRequirement, run_id: str) -> None:
    """
    Execute the MABA pipeline asynchronously.
    Uses graph.astream() so LangGraph runs Step-4 parallel tool calls
    concurrently via asyncio.gather instead of sequentially.
    """
    _jobs[run_id]["status"] = "running"
    _add_log(run_id, "Pipeline started...")

    try:
        # Cosmetic banner — safe to skip on encoding-restricted environments
        try:
            log_pipeline_banner(requirement.project_name)
        except Exception:
            pass

        # Build run directory & context (ensure folder contains run_id for lookup/DOCX export)
        run_dir = make_run_dir(requirement.project_name, run_id=run_id)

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

        graph = build_maba_graph(debug=False)

        initial_message = HumanMessage(
            content=(
                f"New IT project requirement received at {utc_now_str()}.\n"
                f"Run ID: {run_id}\n\n"
                f"{context}\n\n"
                "Please process this requirement through the full MABA pipeline following your execution protocol."
            )
        )

        stream_kwargs: dict = {
            "input": {"messages": [initial_message]},
            "stream_mode": "values",
            "config": {
                "configurable": {"thread_id": run_id},
                "recursion_limit": 150,
                "callbacks": [TokenTrackingCallbackHandler("MABA_Executor")],
            },
        }

        processed_ids: set = set()
        # Buffer full text per agent so we can persist a single output blob
        _agent_buffer: dict[str, list[str]] = {a: [] for a in _AGENT_KEYWORDS.values()}
        _agent_started_at: dict[str, str] = {}
        _active_tool_calls: dict[str, str] = {}  # tool_call_id -> agent_name

        async for chunk in graph.astream(**stream_kwargs):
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

                content = str(msg.content) if msg.content else ""

                # ── Detect tool_calls → agent starting ──────────────────────
                if getattr(msg, "tool_calls", None):
                    for tc in msg.tool_calls:
                        tc_name = tc.get("name", "")
                        tc_id = tc.get("id", "")
                        # Only "task" tool calls represent sub-agent execution.
                        if tc_name != "task":
                            continue

                        args = tc.get("args", {}) or {}
                        # deepagents TaskToolSchema uses "subagent_type", not "agent_name"
                        agent_target = str(
                            args.get("subagent_type", "") or args.get("agent_name", "")
                        ).lower()
                        if not agent_target:
                            continue

                        # Direct lookup first (subagent_type IS the canonical name),
                        # then fall back to substring keyword matching.
                        agent_matched = _AGENT_KEYWORDS.get(agent_target, "")
                        if not agent_matched:
                            for keyword, agent_name in _AGENT_KEYWORDS.items():
                                if keyword in agent_target:
                                    agent_matched = agent_name
                                    break

                        if not agent_matched:
                            continue

                        # Safety: ignore duplicate calls for agents already running/completed
                        current_status = _get_agent_status(run_id, agent_matched)
                        if current_status in ("running", "completed"):
                            continue

                        _set_agent_status(run_id, agent_matched, "running")
                        _add_log(run_id, f"[RUN]  {agent_matched}")
                        if agent_matched not in _agent_started_at:
                            _agent_started_at[agent_matched] = datetime.datetime.now(datetime.timezone.utc).isoformat()
                            save_agent_output(
                                run_id=run_id,
                                agent_name=agent_matched,
                                status="running",
                                started_at=_agent_started_at[agent_matched],
                            )

                        if tc_id:
                            _active_tool_calls[tc_id] = agent_matched

                # ── Detect ToolMessage → agent completed ─────────────────────
                if msg.__class__.__name__ == "ToolMessage":
                    tc_content = str(msg.content) if msg.content is not None else ""
                    tc_id = str(getattr(msg, "tool_call_id", "") or "")

                    # Rely solely on tool_call_id → agent_name mapping.
                    # deepagents ToolMessages may not carry name="task", so we
                    # never filter by name here — only by whether we registered
                    # this tool_call_id when the AIMessage tool_call was seen.
                    agent_matched = _active_tool_calls.get(tc_id, "")
                    if not agent_matched:
                        continue

                    _agent_buffer[agent_matched].append(tc_content)
                    _set_agent_status(run_id, agent_matched, "completed")
                    _add_log(run_id, f"[DONE] {agent_matched}")
                    full_output = "\n".join(_agent_buffer[agent_matched]).strip()
                    save_agent_output(
                        run_id=run_id,
                        agent_name=agent_matched,
                        status="completed",
                        output=full_output,
                        started_at=_agent_started_at.get(agent_matched),
                        finished_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                    )

        # ── Pipeline finished ────────────────────────────────────────────────
        _jobs[run_id]["status"] = "completed"
        _add_log(run_id, "Pipeline completed successfully.")
        update_run_status(run_id, "completed")
        logger.info("API run %s completed.", run_id)

        # ── Auto-generate master report docs ────────────────────────────────
        try:
            from utils.doc_generator import generate_master_docs
            doc_paths = generate_master_docs(run_id)
            md_name  = doc_paths["markdown"].name if doc_paths.get("markdown") else None
            docx_name = doc_paths["docx"].name   if doc_paths.get("docx")     else None
            _add_log(run_id, f"[DOCS] Master report saved: {md_name}" + (f", {docx_name}" if docx_name else ""))
            logger.info("Master docs generated for run %s: %s / %s", run_id, md_name, docx_name)
        except Exception as doc_exc:
            _add_log(run_id, f"[DOCS] Could not generate master report: {doc_exc}")
            logger.warning("generate_master_docs failed for run %s: %s", run_id, doc_exc)

    except Exception as exc:
        _jobs[run_id]["status"] = "failed"
        _add_log(run_id, f"Pipeline FAILED: {exc}")
        update_run_status(run_id, "failed")
        logger.error("API run %s failed: %s", run_id, exc)


def _init_job(run_id: str) -> None:
    """Initialize job tracking state."""
    _jobs[run_id] = {
        "status": "queued",
        "logs": [],
        "agents": {
            agent: {"status": "pending", "tokens": 0, "is_parallel": agent in PARALLEL_AGENTS}
            for agent in AGENT_ORDER
        },
        "total_tokens": 0,
        "deliverables": [],
    }


# ── Endpoints ────────────────────────────────────────────────────────────────

@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "service": "MABA System API v2.0"}


@app.post("/analyze", response_model=AnalyzeResponse)
async def analyze(request: AnalyzeRequest, background_tasks: BackgroundTasks) -> AnalyzeResponse:
    """Trigger a full MABA pipeline analysis."""
    try:
        project_type = ProjectType(request.project_type)
    except ValueError:
        raise HTTPException(400, f"Invalid project_type. Valid values: {[e.value for e in ProjectType]}")

    try:
        priority = PriorityLevel(request.priority)
    except ValueError:
        raise HTTPException(400, f"Invalid priority. Valid values: {[e.value for e in PriorityLevel]}")

    requirement = ClientRequirement(
        project_name=request.project_name,
        project_type=project_type,
        priority=priority,
        requirement_text=request.requirement_text,
        client_name=request.client_name,
        deadline=request.deadline,
        additional_context=request.additional_context,
    )

    run_id = f"run_{uuid.uuid4().hex[:8]}"
    _init_job(run_id)

    # Persist run metadata to SQLite immediately
    upsert_run(
        run_id=run_id,
        project_name=request.project_name,
        project_type=request.project_type,
        priority=request.priority,
        client_name=request.client_name,
        deadline=request.deadline,
        status="queued",
    )

    background_tasks.add_task(_run_pipeline_async, requirement, run_id)

    return AnalyzeResponse(
        run_id=run_id,
        status="queued",
        message="Pipeline started. Poll /status/{run_id} for updates.",
        output_directory=str(OUTPUT_DIR),
    )


@app.post("/upload-requirement")
async def upload_requirement(file: UploadFile = File(...)) -> dict:
    """Accept a .txt file and return its content as text."""
    if not file.filename.endswith(".txt"):
        raise HTTPException(400, "Only .txt files are supported.")
    content = await file.read()
    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError:
        text = content.decode("latin-1")
    return {"filename": file.filename, "content": text, "size": len(content)}


@app.get("/status/{run_id}", response_model=StatusResponse)
async def status(run_id: str) -> StatusResponse:
    """Poll the status of a pipeline run."""
    job = _jobs.get(run_id)
    if not job:
        raise HTTPException(404, f"run_id '{run_id}' not found.")

    # Collect deliverables
    deliverables: list[str] = []
    for d in OUTPUT_DIR.iterdir():
        if d.is_dir() and run_id in d.name:
            deliverables = [f.name for f in sorted(d.iterdir()) if f.is_file()]
            break

    return StatusResponse(
        run_id=run_id,
        status=job["status"],
        logs=job["logs"],
        agents=job["agents"],
        deliverables=deliverables,
        total_tokens=job.get("total_tokens", 0),
    )


@app.get("/jobs")
async def list_jobs() -> dict:
    """List all pipeline jobs and their statuses."""
    return {"jobs": {k: v["status"] for k, v in _jobs.items()}}


# ── History Endpoints (SQLite-backed) ────────────────────────────────────────

@app.get("/history")
async def history_list() -> dict:
    """
    Return all past runs stored in SQLite, ordered newest first.
    Each entry includes run metadata and a summary of agent statuses.
    """
    runs = get_all_runs()
    result = []
    for r in runs:
        agents = get_agent_outputs(r["run_id"])
        result.append({
            **r,
            "agents_summary": [
                {
                    "agent_name":   a["agent_name"],
                    "status":       a["status"],
                    "tokens_total": a["tokens_total"],
                    "started_at":   a["started_at"],
                    "finished_at":  a["finished_at"],
                }
                for a in agents
            ],
        })
    return {"runs": result}


@app.get("/history/{run_id}")
async def history_run(run_id: str) -> dict:
    """
    Return full details for a single run, including every agent's output.
    """
    run = get_run(run_id)
    if not run:
        raise HTTPException(404, f"run_id '{run_id}' not found in history.")
    agents = get_agent_outputs(run_id)
    return {
        "run": run,
        "agents": agents,   # includes full `output` Markdown per agent
    }


@app.get("/history/{run_id}/{agent_name}")
async def history_agent(run_id: str, agent_name: str) -> dict:
    """
    Return the full Markdown output for a specific agent within a run.
    """
    row = get_agent_output(run_id, agent_name)
    if not row:
        raise HTTPException(
            404,
            f"No output found for agent '{agent_name}' in run '{run_id}'.",
        )
    return row


# ── Documentation Generation Endpoints ───────────────────────────────────────

@app.post("/generate-docs/{run_id}")
async def generate_docs(run_id: str) -> dict:
    """
    (Re-)generate the master MABA report for a completed run.

    Reads all completed agent outputs from SQLite and writes:
      • MABA_Master_Report.md
      • MABA_Master_Report.docx  (if python-docx is installed)

    Returns the paths to the generated files.
    """
    run = get_run(run_id)
    if not run:
        raise HTTPException(404, f"run_id '{run_id}' not found.")

    try:
        from utils.doc_generator import generate_master_docs
        doc_paths = generate_master_docs(run_id)
    except Exception as exc:
        logger.error("generate_docs endpoint failed for %s: %s", run_id, exc)
        raise HTTPException(500, f"Document generation failed: {exc}")

    return {
        "run_id":    run_id,
        "markdown":  str(doc_paths["markdown"]) if doc_paths.get("markdown") else None,
        "docx":      str(doc_paths["docx"])     if doc_paths.get("docx")     else None,
        "status":    "generated",
    }


@app.get("/docs/{run_id}/download")
async def download_docs(run_id: str, format: str = "docx") -> FileResponse:
    """
    Download the master report for a run.

    Query params:
        format: "docx" (default) | "md"

    If the file does not exist yet, it is regenerated on the fly.
    """
    if format not in ("docx", "md"):
        raise HTTPException(400, "format must be 'docx' or 'md'")

    run = get_run(run_id)
    if not run:
        raise HTTPException(404, f"run_id '{run_id}' not found.")

    # Locate run directory
    run_dir: Path | None = None
    if OUTPUT_DIR.exists():
        for d in OUTPUT_DIR.iterdir():
            if d.is_dir() and run_id in d.name:
                run_dir = d
                break
    if run_dir is None:
        run_dir = OUTPUT_DIR

    filename = "MABA_Master_Report.docx" if format == "docx" else "MABA_Master_Report.md"
    file_path = run_dir / filename

    # Auto-generate if missing
    if not file_path.exists():
        try:
            from utils.doc_generator import generate_master_docs
            generate_master_docs(run_id)
        except Exception as exc:
            raise HTTPException(500, f"Could not generate report: {exc}")

    if not file_path.exists():
        raise HTTPException(404, f"{filename} not found for run '{run_id}'.")

    media_type = (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        if format == "docx"
        else "text/markdown"
    )
    return FileResponse(
        path=str(file_path),
        filename=filename,
        media_type=media_type,
    )
