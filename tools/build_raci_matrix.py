import json
from langchain_core.tools import tool
from .models import BuildRaciMatrixInput

@tool("build_raci_matrix", args_schema=BuildRaciMatrixInput)
def build_raci_matrix(stakeholders: str, tasks_summary: str) -> str:
    """
    Build a RACI (Responsible, Accountable, Consulted, Informed) matrix.

    Args:
        stakeholders: Comma-separated list of project stakeholders/roles.
        tasks_summary: Summary of major project tasks or phases.

    Returns:
        Markdown-formatted RACI matrix.
    """
    return json.dumps({
        "status": "raci_requested",
        "instruction": (
            "Create a RACI matrix for the project. "
            "Rows = major tasks/phases. Columns = stakeholder roles. "
            "Cells = R (Responsible), A (Accountable), C (Consulted), I (Informed). "
            "Format as a Markdown table."
        ),
        "stakeholders": stakeholders,
        "input_received": tasks_summary[:400],
    })
