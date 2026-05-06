"""
models/schemas.py
-----------------
Pydantic v2 schemas for all agent inputs, outputs, and shared state.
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
    project_vision: str
    objectives: list[str]
    in_scope: list[str]
    out_of_scope: list[str]
    assumptions: list[str]
    preliminary_risks: list[str]
    estimated_timeline: str
    confidence_score: float = Field(ge=0.0, le=1.0)
    clarification_questions: list[str] = Field(default_factory=list)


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
    tasks: list[TaskItem]
    parallel_groups: list[list[str]]
    sequential_chain: list[str]


class RiskItem(BaseModel):
    risk_id: str
    title: str
    description: str
    probability: RiskLevel
    impact: RiskLevel
    mitigation_strategy: str
    owner: str


class RiskAgentOutput(BaseModel):
    risks: list[RiskItem]
    overall_risk_rating: RiskLevel
    risk_summary: str


class EstimationOutput(BaseModel):
    total_story_points: int
    estimated_sprints: int
    sprint_duration_weeks: int
    team_size_recommended: int
    estimated_cost_range: str
    confidence_level: str
    breakdown_by_module: dict[str, str]


class ArchitectureOutput(BaseModel):
    recommended_stack: dict[str, str]
    architecture_pattern: str
    components: list[str]
    integrations: list[str]
    scalability_notes: str
    security_considerations: list[str]


class ComplianceRequirement(BaseModel):
    regulation: str
    requirement: str
    impact: str
    action_required: str


class ComplianceOutput(BaseModel):
    """Output from the Compliance Agent."""
    applicable_regulations: list[str]
    requirements: list[ComplianceRequirement]
    overall_compliance_status: str
    recommendations: list[str]


class UserPersona(BaseModel):
    persona_name: str
    role: str
    goals: list[str]
    pain_points: list[str]
    technical_level: str


class UserJourneyStep(BaseModel):
    step: str
    action: str
    emotion: str
    touchpoint: str


class UserJourneyOutput(BaseModel):
    """Output from the User Journey Agent."""
    personas: list[UserPersona]
    journeys: dict[str, list[UserJourneyStep]]
    key_screens: list[str]
    ux_recommendations: list[str]


class EntityField(BaseModel):
    field_name: str
    data_type: str
    constraints: str
    description: str


class Entity(BaseModel):
    entity_name: str
    table_name: str
    fields: list[EntityField]
    indexes: list[str]


class DatabaseSchemaOutput(BaseModel):
    """Output from the Database Schema Agent."""
    entities: list[Entity]
    relationships: list[str]
    schema_notes: str
    recommended_db_engine: str


class TestCase(BaseModel):
    test_id: str
    title: str
    type: str
    preconditions: str
    steps: list[str]
    expected_result: str
    priority: PriorityLevel


class TestPlanOutput(BaseModel):
    """Output from the Test Plan Agent."""
    test_strategy: str
    test_types: list[str]
    test_cases: list[TestCase]
    testing_tools: list[str]
    entry_exit_criteria: dict[str, str]


# ──────────────────────────────────────────────
# Final Report Schema
# ──────────────────────────────────────────────

class MABAReport(BaseModel):
    """Master report aggregating all agent outputs."""

    project_name: str
    run_id: str = ""
    generated_at: str
    planner_output: Optional[PlannerOutput] = None
    requirements_output: Optional[RequirementAnalyzerOutput] = None
    task_decomposition: Optional[TaskDecomposerOutput] = None
    risk_register: Optional[RiskAgentOutput] = None
    compliance: Optional[ComplianceOutput] = None
    user_journey: Optional[UserJourneyOutput] = None
    database_schema: Optional[DatabaseSchemaOutput] = None
    estimation: Optional[EstimationOutput] = None
    architecture: Optional[ArchitectureOutput] = None
    test_plan: Optional[TestPlanOutput] = None
    qa_passed: bool = False
    qa_score: int = 0
    qa_notes: list[str] = Field(default_factory=list)
    deliverables_generated: list[str] = Field(default_factory=list)
    open_questions: list[str] = Field(default_factory=list)
