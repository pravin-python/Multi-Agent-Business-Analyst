import json
from langchain_core.tools import tool
from .models import IdentifyGapsAndAssumptionsInput

@tool("identify_gaps_and_assumptions", args_schema=IdentifyGapsAndAssumptionsInput)
def identify_gaps_and_assumptions(requirement_text: str) -> str:
    """
    Identify gaps, ambiguities, and assumptions in the requirement.

    Returns a list of open questions and assumptions that need clarification.

    Args:
        requirement_text: The full client requirement description.

    Returns:
        JSON string with gaps, open questions, and logged assumptions.
    """
    return json.dumps({
        "status": "gap_analysis_requested",
        "instruction": (
            "Review the requirement text critically. "
            "List: (1) Unclear or ambiguous areas, "
            "(2) Missing information that blocks analysis, "
            "(3) Assumptions being made by the analyst, "
            "(4) Conflicting statements if any."
        ),
        "input_received": requirement_text[:300],
    })
