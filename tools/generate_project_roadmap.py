import json
from pydantic import BaseModel, Field
from langchain_core.tools import tool
from .models import GenerateProjectRoadmapInput

@tool("generate_project_roadmap", args_schema=GenerateProjectRoadmapInput)
def generate_project_roadmap(tasks_summary: str, sprint_count: int) -> str:
    """
    Generate a phase-wise project roadmap that maps modules to phases
    and carries through the hour estimates from the estimation table.

    Args:
        tasks_summary: Summary of all tasks/modules including their hour estimates.
        sprint_count: Number of sprints estimated.

    Returns:
        JSON instruction for the agent describing the required roadmap format.
    """
    return json.dumps({
        "status": "roadmap_generation_requested",
        "instruction": (
            "Create a phased project roadmap. Each phase must include:\n"
            "  - Phase name and goal\n"
            "  - Sprint numbers (2-week sprints)\n"
            "  - Modules / topics assigned to this phase (from the hour estimation table)\n"
            "  - Cumulative hours for this phase (sum of Total Hours for included modules)\n\n"
            "Standard phases:\n"
            "  Phase 1 — Discovery & Setup      (Sprint 1-2): env setup, architecture, DB schema\n"
            "  Phase 2 — Core Development       (Sprint 3-N): highest-priority modules first\n"
            "  Phase 3 — Integration & Testing  (Sprint N+1 to N+2): third-party APIs, QA cycles\n"
            "  Phase 4 — UAT & Deployment       (Sprint N+3): user acceptance testing, go-live\n\n"
            "End the roadmap with a summary table:\n"
            "  | Phase | Sprints | Modules | Phase Hours | Cumulative Hours |\n"
            "This gives the client a clear view of when each feature is delivered and how hours accumulate."
        ),
        "sprint_count": sprint_count,
        "input_received": tasks_summary[:500],
    })
