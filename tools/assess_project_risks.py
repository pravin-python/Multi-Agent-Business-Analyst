import json
from langchain_core.tools import tool
from .models import AssessProjectRisksInput

@tool("assess_project_risks", args_schema=AssessProjectRisksInput)
def assess_project_risks(project_context: str) -> str:
    """
    Identify and assess project risks with probability-impact matrix.

    Risk categories: Technical, Schedule, Resource, Budget,
    Compliance, Integration, Change Management.

    Args:
        project_context: Combined project scope and requirement context.

    Returns:
        JSON string with risk register items.
    """
    return json.dumps({
        "status": "risk_assessment_requested",
        "instruction": (
            "Identify risks across these categories: "
            "Technical, Schedule, Resource, Budget, Compliance, Integration, Change Management. "
            "For each risk provide: title, description, probability (High/Medium/Low), "
            "impact (High/Medium/Low), mitigation strategy, and owner role."
        ),
        "input_received": project_context[:400],
    })
