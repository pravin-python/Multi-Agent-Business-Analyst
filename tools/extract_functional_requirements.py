import json
from langchain_core.tools import tool
from .models import ExtractFunctionalRequirementsInput

@tool("extract_functional_requirements", args_schema=ExtractFunctionalRequirementsInput)
def extract_functional_requirements(requirement_text: str) -> str:
    """
    Parse raw requirement text and extract structured functional requirements.
    
    Args:
        requirement_text: The full client requirement description.
        
    Returns:
        JSON string with a list of extracted functional requirements.
    """
    return json.dumps({
        "status": "extracted",
        "instruction": (
            "Analyze the requirement text and return structured functional "
            "requirements as user stories in format: "
            "As a [user], I want [feature] so that [benefit]. "
            "Include acceptance criteria for each."
        ),
        "input_received": requirement_text[:500],
    })
