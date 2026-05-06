import json
from langchain_core.tools import tool
from .models import ValidateDeliverableCompletenessInput

@tool("validate_deliverable_completeness", args_schema=ValidateDeliverableCompletenessInput)
def validate_deliverable_completeness(deliverables_list: str, requirements_summary: str) -> str:
    """
    Check whether all expected deliverables are complete and requirements are covered.

    Args:
        deliverables_list: JSON or list of deliverables that have been generated.
        requirements_summary: Original requirements summary for traceability.

    Returns:
        QA report with pass/fail status and gaps.
    """
    return json.dumps({
        "status": "qa_validation_requested",
        "instruction": (
            "Review the deliverables list against the requirements. Check: "
            "(1) All required documents are present (BRD, FRD, Risk Register, Estimation, Architecture). "
            "(2) Requirements traceability — every requirement is addressed. "
            "(3) No contradictions between documents. "
            "(4) Provide a QA score 0–100 and list of gaps."
        ),
        "deliverables": deliverables_list,
        "requirements": requirements_summary[:400],
    })
