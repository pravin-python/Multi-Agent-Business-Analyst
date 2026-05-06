import json
from langchain_core.tools import tool
from .models import ExtractNFRChecklistInput

@tool("extract_nfr_checklist", args_schema=ExtractNFRChecklistInput)
def extract_nfr_checklist(requirement_text: str) -> str:
    """
    Extract Non-Functional Requirements (NFR) from requirement text.

    Categories to check: Performance, Security, Scalability, Availability,
    Maintainability, Usability, Compliance/Regulatory.

    Args:
        requirement_text: The full client requirement description.

    Returns:
        JSON string with NFR categories and their requirements.
    """
    return json.dumps({
        "status": "nfr_extraction_requested",
        "categories": [
            "Performance", "Security", "Scalability",
            "Availability", "Maintainability", "Usability", "Compliance",
        ],
        "instruction": "Identify and detail NFRs from the provided requirement text.",
        "input_received": requirement_text[:300],
    })
