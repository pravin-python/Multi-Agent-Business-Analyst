import json
from langchain_core.tools import tool
from utils import save_markdown
from .models import SaveFrdDocumentInput

@tool("save_frd_document", args_schema=SaveFrdDocumentInput)
def save_frd_document(content: str, project_name: str) -> str:
    """
    Save the Functional Requirements Document (FRD) to the outputs folder.

    Args:
        content: Full FRD content in Markdown format.
        project_name: Name of the project (used in filename).

    Returns:
        Confirmation message with file path.
    """
    filename = f"FRD_{project_name.replace(' ', '_')}"
    path = save_markdown(content, filename)
    return f"FRD saved successfully at: {path}"
