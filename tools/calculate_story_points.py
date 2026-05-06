import json
from langchain_core.tools import tool
from .models import CalculateStoryPointsInput

@tool("calculate_story_points", args_schema=CalculateStoryPointsInput)
def calculate_story_points(requirements_summary: str, team_size: int = 5) -> str:
    """
    Estimate hours per module/topic based on the requirements summary.

    For every distinct module or feature topic identified in the requirements,
    produce a row with: development hours, QA hours, and a row total.
    The final row must be a GRAND TOTAL summing all rows.

    Args:
        requirements_summary: Brief summary of all requirements.
        team_size: Number of developers in the team (default 5).

    Returns:
        JSON instruction for the agent describing the required output format.
    """
    return json.dumps({
        "status": "hours_estimation_requested",
        "instruction": (
            "Produce a topic-by-topic hour estimation table. "
            "For every distinct module or feature identified in the requirements, create one row with:\n"
            "  - #: row number\n"
            "  - Module / Topic: feature name (e.g. 'User Authentication', 'Product Listing', 'Checkout')\n"
            "  - Sub-tasks: comma-separated breakdown (e.g. 'Login, Register, JWT refresh')\n"
            "  - Dev Hours (Low): optimistic estimate\n"
            "  - Dev Hours (High): pessimistic estimate with 20% buffer\n"
            "  - QA Hours: typically 25-30% of Dev Hours High\n"
            "  - Total Hours: Dev Hours High + QA Hours\n"
            "  - Notes: tech stack or complexity remarks\n\n"
            "The LAST ROW must be a bold GRAND TOTAL row summing all Dev Hours Low, "
            "Dev Hours High, QA Hours, and Total Hours columns.\n\n"
            "Use company knowledge (search_company_knowledge) for any module that has a "
            "known standard hour estimate (e.g. Laravel login = 15 hrs). "
            "Apply the 20% buffer to the Dev High column only.\n\n"
            "Also provide:\n"
            "  - Recommended team composition (roles + headcount)\n"
            "  - Derived timeline: Total Hours / (team_size * hours_per_day * working_days_per_week)\n"
            "  - Cost range (USD): Total Hours Low * hourly_rate to Total Hours High * hourly_rate"
        ),
        "team_size": team_size,
        "input_received": requirements_summary[:500],
    })
