import json
from typing import Optional
from langchain_core.tools import tool
from .models import RecommendTechStackInput

@tool("recommend_tech_stack", args_schema=RecommendTechStackInput)
def recommend_tech_stack(
    requirement_summary: str,
    project_type: str,
    scale: Optional[str] = "medium",
) -> str:
    """
    Recommend a technology stack based on project requirements.

    Args:
        requirement_summary: Brief summary of what the system must do.
        project_type: Type of project (web app, mobile, enterprise, etc.).
        scale: Expected scale — 'small', 'medium', or 'large'.

    Returns:
        JSON string with recommended tech stack and justification.
    """
    return json.dumps({
        "status": "tech_stack_recommendation_requested",
        "instruction": (
            "Recommend a complete tech stack including: "
            "Frontend framework, Backend framework/language, Database(s), "
            "Cache layer, Message queue (if needed), Cloud provider, "
            "CI/CD tools, Monitoring & logging. "
            "Justify each choice against the requirements."
        ),
        "project_type": project_type,
        "scale": scale,
        "input_received": requirement_summary[:400],
    })
