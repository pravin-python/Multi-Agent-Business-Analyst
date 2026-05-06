"""
tools/save_excel_report.py
---------------------------
Save structured data (risk register, RACI matrix, estimation) as a
multi-sheet Excel workbook using openpyxl.
"""

from __future__ import annotations

import json
from pathlib import Path
from pydantic import BaseModel, Field
from langchain_core.tools import tool
from utils import get_run_dir
from utils.logger import get_logger

logger = get_logger(__name__)


class SaveExcelReportInput(BaseModel):
    report_type: str = Field(
        ...,
        description=(
            "Type of report: 'risk_register', 'raci_matrix', 'estimation', or 'full_summary'."
        ),
    )
    data_json: str = Field(
        ...,
        description="JSON string containing the structured data to write into Excel.",
    )
    project_name: str = Field(..., description="Project name used in the filename.")


@tool("save_excel_report", args_schema=SaveExcelReportInput)
def save_excel_report(report_type: str, data_json: str, project_name: str) -> str:
    """
    Save structured agent output (risk register, RACI matrix, estimation breakdown)
    as a formatted Excel workbook with multiple sheets.

    Args:
        report_type: One of 'risk_register', 'raci_matrix', 'estimation', 'full_summary'.
        data_json: JSON string with the structured data.
        project_name: Used for filename generation.

    Returns:
        Path to saved Excel file.
    """
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        from openpyxl.utils import get_column_letter
    except ImportError:
        return (
            "openpyxl not installed. Run: pip install openpyxl  "
            "Install it to enable Excel report generation."
        )

    try:
        data = json.loads(data_json)
    except json.JSONDecodeError:
        data = {"raw": data_json}

    wb = openpyxl.Workbook()
    wb.remove(wb.active)

    safe_name = project_name.replace(" ", "_")

    HEADER_FILL = PatternFill("solid", fgColor="1F4E79")
    HEADER_FONT = Font(color="FFFFFF", bold=True)
    ALT_FILL    = PatternFill("solid", fgColor="D6E4F0")
    BORDER      = Border(
        left=Side(style="thin"), right=Side(style="thin"),
        top=Side(style="thin"), bottom=Side(style="thin"),
    )

    def style_header(ws, row_num: int, num_cols: int) -> None:
        for col in range(1, num_cols + 1):
            cell = ws.cell(row=row_num, column=col)
            cell.fill = HEADER_FILL
            cell.font = HEADER_FONT
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            cell.border = BORDER

    def style_data_row(ws, row_num: int, num_cols: int, alt: bool) -> None:
        fill = ALT_FILL if alt else PatternFill("solid", fgColor="FFFFFF")
        for col in range(1, num_cols + 1):
            cell = ws.cell(row=row_num, column=col)
            cell.fill = fill
            cell.alignment = Alignment(wrap_text=True, vertical="center")
            cell.border = BORDER

    def auto_fit(ws) -> None:
        for col in ws.columns:
            max_len = max((len(str(c.value or "")) for c in col), default=10)
            ws.column_dimensions[get_column_letter(col[0].column)].width = min(max_len + 4, 50)

    # ── Risk Register ──────────────────────────
    if report_type in ("risk_register", "full_summary"):
        ws = wb.create_sheet("Risk Register")
        headers = ["Risk ID", "Category", "Title", "Probability", "Impact", "Rating", "Mitigation", "Owner"]
        for col, h in enumerate(headers, 1):
            ws.cell(row=1, column=col, value=h)
        style_header(ws, 1, len(headers))

        risks = data.get("risks", data.get("risk_register", []))
        if isinstance(risks, list):
            for r_idx, risk in enumerate(risks, 2):
                if isinstance(risk, dict):
                    row_data = [
                        risk.get("risk_id", f"R-{r_idx:03d}"),
                        risk.get("category", ""),
                        risk.get("title", risk.get("name", "")),
                        risk.get("probability", ""),
                        risk.get("impact", ""),
                        risk.get("rating", ""),
                        risk.get("mitigation_strategy", risk.get("mitigation", "")),
                        risk.get("owner", ""),
                    ]
                    for col, val in enumerate(row_data, 1):
                        ws.cell(row=r_idx, column=col, value=str(val))
                    style_data_row(ws, r_idx, len(headers), r_idx % 2 == 0)
        auto_fit(ws)

    # ── RACI Matrix ────────────────────────────
    if report_type in ("raci_matrix", "full_summary"):
        ws = wb.create_sheet("RACI Matrix")
        raci = data.get("raci", data.get("matrix", {}))
        stakeholders = data.get("stakeholders", [])
        tasks = data.get("tasks", list(raci.keys()) if isinstance(raci, dict) else [])

        if tasks and stakeholders:
            headers = ["Task / Phase"] + stakeholders
            for col, h in enumerate(headers, 1):
                ws.cell(row=1, column=col, value=h)
            style_header(ws, 1, len(headers))

            for r_idx, task in enumerate(tasks, 2):
                ws.cell(row=r_idx, column=1, value=task)
                task_raci = raci.get(task, {}) if isinstance(raci, dict) else {}
                for c_idx, sh in enumerate(stakeholders, 2):
                    ws.cell(row=r_idx, column=c_idx, value=task_raci.get(sh, ""))
                style_data_row(ws, r_idx, len(headers), r_idx % 2 == 0)
        else:
            ws.cell(row=1, column=1, value="RACI data provided in raw format:")
            ws.cell(row=2, column=1, value=str(data))
        auto_fit(ws)

    # ── Estimation ─────────────────────────────
    if report_type in ("estimation", "full_summary"):
        ws = wb.create_sheet("Estimation")
        headers = ["Module", "Story Points", "Sprints", "Hours (Est.)", "Cost Range (USD)"]
        for col, h in enumerate(headers, 1):
            ws.cell(row=1, column=col, value=h)
        style_header(ws, 1, len(headers))

        breakdown = data.get("breakdown_by_module", data.get("modules", {}))
        if isinstance(breakdown, dict):
            for r_idx, (module, detail) in enumerate(breakdown.items(), 2):
                ws.cell(row=r_idx, column=1, value=module)
                ws.cell(row=r_idx, column=2, value=str(detail))
                style_data_row(ws, r_idx, len(headers), r_idx % 2 == 0)

        summary_row = len(breakdown) + 3 if isinstance(breakdown, dict) else 3
        summary_headers = ["Total Story Points", "Total Sprints", "Team Size", "Total Cost Range"]
        summary_vals = [
            data.get("total_story_points", ""),
            data.get("estimated_sprints", ""),
            data.get("team_size_recommended", ""),
            data.get("estimated_cost_range", ""),
        ]
        for col, (h, v) in enumerate(zip(summary_headers, summary_vals), 1):
            ws.cell(row=summary_row, column=col, value=h).font = Font(bold=True)
            ws.cell(row=summary_row + 1, column=col, value=str(v))
        auto_fit(ws)

    # ── Summary Sheet ──────────────────────────
    if report_type == "full_summary":
        ws = wb.create_sheet("Summary", 0)
        ws.cell(row=1, column=1, value=f"MABA Report — {project_name}").font = Font(bold=True, size=16)
        ws.cell(row=3, column=1, value="See individual sheets for Risk Register, RACI Matrix, and Estimation.")
        auto_fit(ws)

    filename = f"MABA_Excel_{safe_name}"
    out_path = get_run_dir() / f"{filename}.xlsx"
    wb.save(str(out_path))
    logger.info("Excel saved → %s", out_path)
    return f"Excel report saved at: {out_path}"
