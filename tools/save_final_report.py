import json
from langchain_core.tools import tool
from utils import save_json, utc_now_str
from .models import SaveFinalReportInput

@tool("save_final_report", args_schema=SaveFinalReportInput)
def save_final_report(report_json: str, project_name: str) -> str:
    """
    Save the final aggregated MABA report as a JSON file.

    Args:
        report_json: JSON string of the complete MABAReport.
        project_name: Project name for filename.

    Returns:
        Confirmation message with file path.
    """
    try:
        data = json.loads(report_json)
    except json.JSONDecodeError:
        data = {"raw_output": report_json}

    data["saved_at"] = utc_now_str()
    filename = f"MABA_Report_{project_name.replace(' ', '_')}"
    path = save_json(data, filename)
    return f"Final MABA report saved at: {path}"
