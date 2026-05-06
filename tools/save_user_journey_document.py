import json
from langchain_core.tools import tool
from pydantic import BaseModel, Field
from utils import save_markdown


class SaveUserJourneyInput(BaseModel):
    content: str = Field(..., description="Full User Journey and Personas document in Markdown format.")
    project_name: str = Field(..., description="Name of the project (used in filename).")


@tool("save_user_journey_document", args_schema=SaveUserJourneyInput)
def save_user_journey_document(content: str, project_name: str) -> str:
    """
    Save the User Journey Map and Personas document to the outputs folder.

    Args:
        content: Full user journey document content in Markdown format.
        project_name: Name of the project (used in filename).

    Returns:
        Confirmation message with file path.
    """
    filename = f"UserJourney_{project_name.replace(' ', '_')}"
    path = save_markdown(content, filename)
    return f"User Journey document saved successfully at: {path}"
