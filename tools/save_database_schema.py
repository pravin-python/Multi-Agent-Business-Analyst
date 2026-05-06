import json
from langchain_core.tools import tool
from pydantic import BaseModel, Field
from utils import save_markdown


class SaveDatabaseSchemaInput(BaseModel):
    content: str = Field(..., description="Full Database Schema document in Markdown format.")
    project_name: str = Field(..., description="Name of the project (used in filename).")


@tool("save_database_schema", args_schema=SaveDatabaseSchemaInput)
def save_database_schema(content: str, project_name: str) -> str:
    """
    Save the Database Schema design (ERD, table definitions, indexes) to the outputs folder.

    Args:
        content: Full database schema document in Markdown format.
        project_name: Name of the project (used in filename).

    Returns:
        Confirmation message with file path.
    """
    filename = f"DatabaseSchema_{project_name.replace(' ', '_')}"
    path = save_markdown(content, filename)
    return f"Database Schema saved successfully at: {path}"
