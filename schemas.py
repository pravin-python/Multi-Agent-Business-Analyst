"""
models/schemas.py
-----------------
Pydantic v2 schemas for all agent inputs, outputs, and shared state.
Using strict typing to ensure data integrity across the agent pipeline.
"""

from __future__ import annotations

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


# ──────────────────────────────────────────────
# Enums
# ──────────────────────────────────────────────

class ProjectType(str, Enum):
    NEW_BUILD    = "new_build"
    ENHANCEMENT  = "enhancement"
    MIGRATION    = "migration"
    INTEGRATION  = "integration"


class PriorityLevel(str, Enum):
    CRITICAL = "critical"
    HIGH     = "high"
    MEDIUM   = "medium"
    LOW      = "low"


class RiskLevel(str, Enum):
    HIGH   = "high"
    MEDIUM = "medium"
    LOW    = "low"


class AgentStatus(str, Enum):
    PENDING   = "pending"
    RUNNING   = "running"
    COMPLETED = "completed"
    FAILED    = "failed"
    SKIPPED   = "skipped"


# ──────────────────────────────────────────────
# Input Schema
# ──────────────────────────────────────────────

class ClientRequirement(BaseModel):
    """Raw requirement received from client."""

    project_name: str = Field(..., description="Name of the project")
    project_type: ProjectType = Field(..., description="Type of project")
    priority: PriorityLevel = Field(default=PriorityLevel.HIGH)
    requirement_text: str = Field(..., description="Full requirement description from client")
    additional_context: Optional[str] = Field(None, description="Any extra context or attachments")
    client_name: Optional[str] = Field(None, description="Client or stakeholder name")
    deadline: Optional[str] = Field(None, description="Project deadline if known")


# ──────────────────────────────────────────────
# Agent Output Schemas
# ──────────────────────────────────────────────

class PlannerOutput(BaseModel):
    """Output from the Planner Agent."""

    project_vision: str
    objectives: list[str]
    in_scope: list[str]
    out_of_scope: list[str]
    assumptions: list[str]
    preliminary_risks: list[str]
    estimated_timeline: str
    confidence_score: float = Field(ge=0.0, le=1.0)


class FunctionalRequirement(BaseModel):
    req_id: str
    title: str
    user_story: str
    acceptance_criteria: list[str]
    priority: PriorityLevel


class NonFunctionalRequirement(BaseModel):
    category: str
    description: str
    metric: str
    target_value: str


class RequirementAnalyzerOutput(BaseModel):
    """Output from the Requirement Analyzer Agent."""

    functional_requirements: list[FunctionalRequirement]
    non_functional_requirements: list[NonFunctionalRequirement]
    open_questions: list[str]
    dependencies: list[str]
    integration_points: list[str]
    data_requirements: list[str]


class TaskItem(BaseModel):
    task_id: str
    title: str
    description: str
    assigned_agent: str
    priority: PriorityLevel
    depends_on: list[str] = Field(default_factory=list)
    estimated_hours: Optional[float] = None


class TaskDecomposerOutput(BaseModel):
    """Output from the Task Decomposer Agent."""

    tasks: list[TaskItem]
    parallel_groups: list[list[str]]   # task_ids that can run in parallel
    sequential_chain: list[str]         # task_ids that must run sequentially


class RiskItem(BaseModel):
    risk_id: str
    title: str
    description: str
    probability: RiskLevel
    impact: RiskLevel
    mitigation_strategy: str
    owner: str


class RiskAgentOutput(BaseModel):
    """Output from the Risk Agent."""

    risks: list[RiskItem]
    overall_risk_rating: RiskLevel
    risk_summary: str


class EstimationOutput(BaseModel):
    """Output from the Estimation Agent."""

    total_story_points: int
    estimated_sprints: int
    sprint_duration_weeks: int
    team_size_recommended: int
    estimated_cost_range: str
    confidence_level: str
    breakdown_by_module: dict[str, str]


class ArchitectureOutput(BaseModel):
    """Output from the Architecture Agent."""

    recommended_stack: dict[str, str]
    architecture_pattern: str
    components: list[str]
    integrations: list[str]
    scalability_notes: str
    security_considerations: list[str]


# ──────────────────────────────────────────────
# Final Report Schema
# ──────────────────────────────────────────────

class MABAReport(BaseModel):
    """Master report aggregating all agent outputs."""

    project_name: str
    generated_at: str
    planner_output: Optional[PlannerOutput] = None
    requirements_output: Optional[RequirementAnalyzerOutput] = None
    task_decomposition: Optional[TaskDecomposerOutput] = None
    risk_register: Optional[RiskAgentOutput] = None
    estimation: Optional[EstimationOutput] = None
    architecture: Optional[ArchitectureOutput] = None
    qa_passed: bool = False
    qa_notes: list[str] = Field(default_factory=list)
    deliverables_generated: list[str] = Field(default_factory=list)
