import json
from langchain_core.tools import tool
from .models import GenerateProjectRoadmapInput

@tool("generate_project_roadmap", args_schema=GenerateProjectRoadmapInput)
def generate_project_roadmap(tasks_summary: str, sprint_count: int) -> str:
    """
    Generate a phase-wise project roadmap from task summary.

    Args:
        tasks_summary: Summary of all tasks and modules.
        sprint_count: Number of sprints estimated.

    Returns:
        Markdown-formatted roadmap string.
    """
    return json.dumps({
        "status": "roadmap_generation_requested",
        "instruction": (
            "Create a phased project roadmap with: "
            "Phase 1 (Discovery & Setup), Phase 2 (Core Development), "
            "Phase 3 (Integration & Testing), Phase 4 (Deployment & Handover). "
            "Assign tasks to phases and indicate sprint numbers."
        ),
        "sprint_count": sprint_count,
        "input_received": tasks_summary[:400],
    })
