"""
tools/save_validation_report.py
---------------------------------
Saves the Validator Agent's final report as both Markdown and DOCX
in the current run's output directory.
"""

import json

from langchain_core.tools import tool

from .models import SaveValidationReportInput


@tool("save_validation_report", args_schema=SaveValidationReportInput)
def save_validation_report(
    content: str,
    project_name: str,
    overall_score: int,
    validation_status: str,
) -> str:
    """
    Persist the Validator Agent's final report to disk.

    Saves two files in the current run output directory:
      • <project_slug>_validation_report.md
      • <project_slug>_validation_report.docx  (if python-docx is installed)

    Args:
        content:           Complete Markdown content of the validation report.
        project_name:      Project name (used to derive the output filename).
        overall_score:     Overall validation score 0–100.
        validation_status: One of: APPROVED, WARNING, REJECTED.

    Returns:
        JSON confirmation with saved file paths.
    """
    from utils.helpers import get_run_dir, slug

    run_dir = get_run_dir()
    safe_name = slug(project_name)
    md_path = run_dir / f"{safe_name}_validation_report.md"

    # ── Markdown ─────────────────────────────────────────────────────────────
    md_path.write_text(content, encoding="utf-8")

    # ── DOCX ─────────────────────────────────────────────────────────────────
    docx_path_str: str | None = None
    _note: str
    try:
        from utils.docx_writer import markdown_to_docx

        docx_path = run_dir / f"{safe_name}_validation_report.docx"
        markdown_to_docx(
            content=content,
            title=f"Validation Report — {project_name}",
            out_path=docx_path,
        )
        docx_path_str = str(docx_path)
        _note = "Both Markdown and DOCX saved successfully."
    except Exception as exc:
        docx_path_str = None
        _note = f"Markdown saved; DOCX skipped: {exc}"

    status_emoji = {"APPROVED": "✅", "WARNING": "⚠️", "REJECTED": "❌"}.get(
        validation_status.upper(), "📋"
    )

    return json.dumps({
        "status": "saved",
        "validation_status": validation_status.upper(),
        "overall_score": overall_score,
        "status_emoji": status_emoji,
        "markdown_path": str(md_path),
        "docx_path": docx_path_str,
        "note": _note,
        "instruction": (
            f"Validation report saved ({status_emoji} {validation_status.upper()}, "
            f"score {overall_score}/100). "
            "Tell the executor that validation is complete. Include the overall_score "
            "and validation_status in your final summary message."
        ),
    }, ensure_ascii=False)
