from pydantic import BaseModel, Field
from typing import Optional

class ExtractFunctionalRequirementsInput(BaseModel):
    """Input for extracting functional requirements."""
    requirement_text: str = Field(..., description="The full client requirement description.")

class ExtractNFRChecklistInput(BaseModel):
    """Input for extracting NFR checklist."""
    requirement_text: str = Field(..., description="The full client requirement description.")

class IdentifyGapsAndAssumptionsInput(BaseModel):
    """Input for identifying gaps and assumptions."""
    requirement_text: str = Field(..., description="The full client requirement description.")

class SaveBrdDocumentInput(BaseModel):
    """Input for saving BRD document."""
    content: str = Field(..., description="Full BRD content in Markdown format.")
    project_name: str = Field(..., description="Name of the project (used in filename).")

class SaveFrdDocumentInput(BaseModel):
    """Input for saving FRD document."""
    content: str = Field(..., description="Full FRD content in Markdown format.")
    project_name: str = Field(..., description="Name of the project (used in filename).")

class SaveSrsDocumentInput(BaseModel):
    """Input for saving SRS document."""
    content: str = Field(..., description="Full SRS content in Markdown format.")
    project_name: str = Field(..., description="Name of the project (used in filename).")

class CalculateStoryPointsInput(BaseModel):
    """Input for calculating story points."""
    requirements_summary: str = Field(..., description="Brief summary of all requirements.")
    team_size: int = Field(5, description="Number of developers in the team (default 5).")

class GenerateProjectRoadmapInput(BaseModel):
    """Input for generating project roadmap."""
    tasks_summary: str = Field(..., description="Summary of all tasks and modules.")
    sprint_count: int = Field(..., description="Number of sprints estimated.")

class AssessProjectRisksInput(BaseModel):
    """Input for assessing project risks."""
    project_context: str = Field(..., description="Combined project scope and requirement context.")

class RecommendTechStackInput(BaseModel):
    """Input for recommending tech stack."""
    requirement_summary: str = Field(..., description="Brief summary of what the system must do.")
    project_type: str = Field(..., description="Type of project (web app, mobile, enterprise, etc.).")
    scale: Optional[str] = Field("medium", description="Expected scale — 'small', 'medium', or 'large'.")

class BuildRaciMatrixInput(BaseModel):
    """Input for building RACI matrix."""
    stakeholders: str = Field(..., description="Comma-separated list of project stakeholders/roles.")
    tasks_summary: str = Field(..., description="Summary of major project tasks or phases.")

class ValidateDeliverableCompletenessInput(BaseModel):
    """Input for validating deliverable completeness."""
    deliverables_list: str = Field(..., description="JSON or list of deliverables that have been generated.")
    requirements_summary: str = Field(..., description="Original requirements summary for traceability.")

class SaveFinalReportInput(BaseModel):
    """Input for saving the final report."""
    report_json: str = Field(..., description="JSON string of the complete MABAReport.")
    project_name: str = Field(..., description="Project name for filename.")
