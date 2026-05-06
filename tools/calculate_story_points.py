import json
from langchain_core.tools import tool
from .models import CalculateStoryPointsInput

@tool("calculate_story_points", args_schema=CalculateStoryPointsInput)
def calculate_story_points(requirements_summary: str, team_size: int = 5) -> str:
    """
    Estimate story points and sprint count based on requirements summary.

    Uses analogy-based estimation. For production, integrate with your
    historical velocity data.

    Args:
        requirements_summary: Brief summary of all requirements.
        team_size: Number of developers in the team (default 5).

    Returns:
        JSON string with estimation breakdown.
    """
    return json.dumps({
        "status": "estimation_requested",
        "instruction": (
            "Based on the requirements summary, provide: "
            "(1) Total story points estimate, "
            "(2) Recommended sprint count (2-week sprints), "
            "(3) Team composition needed, "
            "(4) High/medium/low complexity module breakdown, "
            "(5) Cost range estimate (use market rates for the tech stack)."
        ),
        "team_size": team_size,
        "input_received": requirements_summary[:400],
    })
