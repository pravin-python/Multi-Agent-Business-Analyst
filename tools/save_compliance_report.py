import json
from langchain_core.tools import tool
from pydantic import BaseModel, Field
from utils import save_markdown


class SaveComplianceReportInput(BaseModel):
    content: str = Field(..., description="Full Compliance Report content in Markdown format.")
    project_name: str = Field(..., description="Name of the project (used in filename).")


@tool("save_compliance_report", args_schema=SaveComplianceReportInput)
def save_compliance_report(content: str, project_name: str) -> str:
    """
    Save the Compliance Report (GDPR, SOC2, HIPAA, PCI-DSS analysis) to the outputs folder.

    Args:
        content: Full compliance report content in Markdown format.
        project_name: Name of the project (used in filename).

    Returns:
        Confirmation message with file path.
    """
    filename = f"Compliance_{project_name.replace(' ', '_')}"
    path = save_markdown(content, filename)
    return f"Compliance Report saved successfully at: {path}"
