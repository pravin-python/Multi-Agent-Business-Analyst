from pydantic import BaseModel, Field
from typing import Optional


class ExtractFunctionalRequirementsInput(BaseModel):
    requirement_text: str = Field(..., description="The full client requirement description.")


class ExtractNFRChecklistInput(BaseModel):
    requirement_text: str = Field(..., description="The full client requirement description.")


class IdentifyGapsAndAssumptionsInput(BaseModel):
    requirement_text: str = Field(..., description="The full client requirement description.")


class SaveBrdDocumentInput(BaseModel):
    content: str = Field(..., description="Full BRD content in Markdown format.")
    project_name: str = Field(..., description="Name of the project (used in filename).")


class SaveFrdDocumentInput(BaseModel):
    content: str = Field(..., description="Full FRD content in Markdown format.")
    project_name: str = Field(..., description="Name of the project (used in filename).")


class SaveSrsDocumentInput(BaseModel):
    content: str = Field(..., description="Full SRS content in Markdown format.")
    project_name: str = Field(..., description="Name of the project (used in filename).")


class CalculateStoryPointsInput(BaseModel):
    requirements_summary: str = Field(..., description="Brief summary of all requirements.")
    team_size: int = Field(5, description="Number of developers in the team (default 5).")


class GenerateProjectRoadmapInput(BaseModel):
    tasks_summary: str = Field(..., description="Summary of all tasks and modules.")
    sprint_count: int = Field(..., description="Number of sprints estimated.")


class AssessProjectRisksInput(BaseModel):
    project_context: str = Field(..., description="Combined project scope and requirement context.")


class RecommendTechStackInput(BaseModel):
    requirement_summary: str = Field(..., description="Brief summary of what the system must do.")
    project_type: str = Field(..., description="Type of project (web app, mobile, enterprise, etc.).")
    scale: Optional[str] = Field("medium", description="Expected scale — 'small', 'medium', or 'large'.")


class BuildRaciMatrixInput(BaseModel):
    stakeholders: str = Field(..., description="Comma-separated list of project stakeholders/roles.")
    tasks_summary: str = Field(..., description="Summary of major project tasks or phases.")


class ValidateDeliverableCompletenessInput(BaseModel):
    deliverables_list: str = Field(..., description="JSON or list of deliverables that have been generated.")
    requirements_summary: str = Field(..., description="Original requirements summary for traceability.")


class SaveFinalReportInput(BaseModel):
    report_json: str = Field(..., description="JSON string of the complete MABAReport.")
    project_name: str = Field(..., description="Project name for filename.")


class WebSearchInput(BaseModel):
    query: str = Field(..., description="The search query to look up current information about.")
    max_results: int = Field(5, description="Maximum number of results to return (1-10).")


class SaveDocxInput(BaseModel):
    content: str = Field(..., description="Markdown content to convert to DOCX.")
    filename: str = Field(..., description="Output filename without extension.")
    title: str = Field(..., description="Document title shown on the cover page.")


class SaveExcelReportInput(BaseModel):
    report_type: str = Field(..., description="Type of report: 'risk_register', 'raci_matrix', 'estimation', or 'full_summary'.")
    data_json: str = Field(..., description="JSON string containing the structured data to write into Excel.")
    project_name: str = Field(..., description="Project name used in the filename.")


class SaveTestPlanInput(BaseModel):
    content: str = Field(..., description="Full Test Plan content in Markdown format.")
    project_name: str = Field(..., description="Name of the project (used in filename).")


class SaveComplianceReportInput(BaseModel):
    content: str = Field(..., description="Full Compliance Report content in Markdown format.")
    project_name: str = Field(..., description="Name of the project (used in filename).")


class SaveUserJourneyInput(BaseModel):
    content: str = Field(..., description="Full User Journey and Personas document in Markdown format.")
    project_name: str = Field(..., description="Name of the project (used in filename).")


class SaveDatabaseSchemaInput(BaseModel):
    content: str = Field(..., description="Full Database Schema document in Markdown format.")
    project_name: str = Field(..., description="Name of the project (used in filename).")


class RequestClarificationInput(BaseModel):
    questions: str = Field(..., description="Numbered list of clarification questions, one per line.")
    context: str = Field(..., description="Brief explanation of WHY clarification is needed.")


class SearchCompanyKnowledgeInput(BaseModel):
    query: str = Field(..., description="The topic, technology, or module to search for in the company knowledge database.")


# ── Validator Agent Input Schemas ─────────────────────────────────────────────

class ValidateSOPComplianceInput(BaseModel):
    document_type: str = Field(
        ...,
        description=(
            "Type of document to validate. One of: BRD, FRD, SRS, PLANNER, REQUIREMENTS, "
            "ARCHITECTURE, RISK, COMPLIANCE, ESTIMATION, TEST_PLAN, DOCUMENTATION. "
            "Agent names such as 'planner_agent' are also accepted."
        ),
    )
    document_content: str = Field(
        ...,
        description="Full Markdown output of the agent whose SOP compliance is being checked.",
    )
    agent_name: str = Field(
        ...,
        description="Human-readable agent name used in the report label (e.g. 'Planner Agent').",
    )


class ValidateHoursEstimationInput(BaseModel):
    estimation_content: str = Field(
        ...,
        description=(
            "The hours estimation table or section from the estimation_agent (or planner_agent) "
            "output — the Markdown table listing hours per module."
        ),
    )
    project_type: str = Field(
        ...,
        description="Project category used to find matching baselines in ChromaDB (e.g. 'web', 'mobile', 'AI', 'e-commerce').",
    )
    modules: str = Field(
        ...,
        description=(
            "Comma-separated list of modules listed in the estimation "
            "(e.g. 'Authentication, Dashboard, Payment Gateway, Notifications, Admin Panel')."
        ),
    )


class ValidatePolicyComplianceInput(BaseModel):
    plan_content: str = Field(
        ...,
        description=(
            "Combined output from relevant previous agents (Markdown). Should include tech stack "
            "choices, architecture decisions, compliance mentions, and rate/billing info."
        ),
    )
    check_types: str = Field(
        ...,
        description=(
            "Comma-separated list of policy areas to validate. "
            "Supported: tech_stack, billing, estimation, compliance, architecture. "
            "Example: 'tech_stack,billing,compliance,architecture'."
        ),
    )
    project_type: str = Field(
        ...,
        description="Project category (e.g. 'web', 'mobile', 'AI') to refine ChromaDB queries.",
    )


class SaveValidationReportInput(BaseModel):
    content: str = Field(
        ...,
        description="Complete Markdown content of the final Validation Report.",
    )
    project_name: str = Field(
        ...,
        description="Project name used to derive the output filename.",
    )
    overall_score: int = Field(
        ...,
        description="Overall validation score 0–100 (weighted average of SOP, estimation, and policy scores).",
    )
    validation_status: str = Field(
        ...,
        description="Final verdict: APPROVED (score ≥ 80), WARNING (60–79), or REJECTED (< 60).",
    )
