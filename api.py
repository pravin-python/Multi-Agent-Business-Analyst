"""
api.py  (updated)
-----------------
Added CORS middleware and a /upload-requirement endpoint.
"""

from __future__ import annotations

import asyncio
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Optional

try:
    from fastapi import FastAPI, BackgroundTasks, HTTPException, UploadFile, File
    from fastapi.middleware.cors import CORSMiddleware
    from fastapi.responses import FileResponse, JSONResponse
    from pydantic import BaseModel as APIBaseModel
except ImportError:
    raise ImportError("FastAPI not installed. Run: pip install fastapi uvicorn python-multipart")

from config import OUTPUT_DIR
from models import ClientRequirement, ProjectType, PriorityLevel
from main import run
from utils import get_logger
from db import init_db, upsert_run, get_all_runs, get_run, get_agent_outputs, get_agent_output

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


# ── Background Runner ────────────────────────────────────────────────────────

def _run_pipeline(requirement: ClientRequirement, run_id: str) -> None:
    """Execute the MABA pipeline in a background thread."""
    try:
        _jobs[run_id]["status"] = "running"
        _jobs[run_id]["logs"].append("Pipeline started...")
        run(requirement, debug=False, versioning=True)
        _jobs[run_id]["status"] = "completed"
        _jobs[run_id]["logs"].append("Pipeline completed successfully.")
        # Mark all pending agents as completed when pipeline finishes
        for agent in AGENT_ORDER:
            if _jobs[run_id]["agents"][agent]["status"] == "pending":
                _jobs[run_id]["agents"][agent]["status"] = "completed"
        logger.info("API run %s completed.", run_id)
    except Exception as exc:
        _jobs[run_id]["status"] = "failed"
        _jobs[run_id]["logs"].append(f"Pipeline FAILED: {exc}")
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

    background_tasks.add_task(_run_pipeline, requirement, run_id)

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
