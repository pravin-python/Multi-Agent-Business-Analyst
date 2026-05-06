import json
from langchain_core.tools import tool
from pydantic import BaseModel, Field
from utils import save_markdown


class SaveTestPlanInput(BaseModel):
    content: str = Field(..., description="Full Test Plan content in Markdown format.")
    project_name: str = Field(..., description="Name of the project (used in filename).")


@tool("save_test_plan_document", args_schema=SaveTestPlanInput)
def save_test_plan_document(content: str, project_name: str) -> str:
    """
    Save the Test Plan document to the outputs folder as Markdown.

    Args:
        content: Full test plan content in Markdown format.
        project_name: Name of the project (used in filename).

    Returns:
        Confirmation message with file path.
    """
    filename = f"TestPlan_{project_name.replace(' ', '_')}"
    path = save_markdown(content, filename)
    return f"Test Plan saved successfully at: {path}"
