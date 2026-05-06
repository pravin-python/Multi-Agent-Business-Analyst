import json
from langchain_core.tools import tool
from utils import save_markdown
from .models import SaveSrsDocumentInput

@tool("save_srs_document", args_schema=SaveSrsDocumentInput)
def save_srs_document(content: str, project_name: str) -> str:
    """
    Save the Software Requirements Specification (SRS) to the outputs folder.

    Args:
        content: Full SRS content in Markdown format.
        project_name: Name of the project (used in filename).

    Returns:
        Confirmation message with file path.
    """
    filename = f"SRS_{project_name.replace(' ', '_')}"
    path = save_markdown(content, filename)
    return f"SRS saved successfully at: {path}"
