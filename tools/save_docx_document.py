"""
tools/save_docx_document.py
----------------------------
Save any agent document (BRD, FRD, SRS, Test Plan, etc.) as a DOCX file.
Delegates to utils.docx_writer for the Markdown-to-DOCX conversion logic.
"""

from __future__ import annotations

from pydantic import BaseModel, Field
from langchain_core.tools import tool
from utils import get_run_dir
from utils.logger import get_logger

logger = get_logger(__name__)


class SaveDocxInput(BaseModel):
    content: str  = Field(..., description="Markdown content to convert to DOCX.")
    filename: str = Field(..., description="Output filename without extension (e.g. 'BRD_MyProject').")
    title: str    = Field(..., description="Document title shown on the cover page.")


@tool("save_docx_document", args_schema=SaveDocxInput)
def save_docx_document(content: str, filename: str, title: str) -> str:
    """
    Convert Markdown content into a professional Word document (.docx).
    Headings (# ## ###) become Word heading styles; lists become bullet points.

    Args:
        content:  Markdown-formatted document content.
        filename: Output filename without extension.
        title:    Document title for the cover heading.

    Returns:
        Confirmation message with saved file path.
    """
    try:
        from utils.docx_writer import markdown_to_docx
    except ImportError:
        return (
            "python-docx not installed. Run: pip install python-docx  "
            f"Markdown fallback: {filename}.md was saved separately."
        )

    out_path = get_run_dir() / f"{filename}.docx"
    saved = markdown_to_docx(content=content, title=title, out_path=out_path)
    logger.info("DOCX saved → %s", saved)
    return f"DOCX document saved at: {saved}"
