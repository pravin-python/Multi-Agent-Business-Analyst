import json
from langchain_core.tools import tool
from utils import save_markdown
from .models import SaveBrdDocumentInput

@tool("save_brd_document", args_schema=SaveBrdDocumentInput)
def save_brd_document(content: str, project_name: str) -> str:
    """
    Save the Business Requirements Document (BRD) to the outputs folder.

    Args:
        content: Full BRD content in Markdown format.
        project_name: Name of the project (used in filename).

    Returns:
        Confirmation message with file path.
    """
    filename = f"BRD_{project_name.replace(' ', '_')}"
    path = save_markdown(content, filename)
    return f"BRD saved successfully at: {path}"
