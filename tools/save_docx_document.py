"""
tools/save_docx_document.py
----------------------------
Save any agent document (BRD, FRD, SRS, Test Plan, etc.) as a DOCX file
using python-docx with proper heading and paragraph parsing.
"""

from __future__ import annotations

import re
from pathlib import Path
from pydantic import BaseModel, Field
from langchain_core.tools import tool
from utils import get_run_dir
from utils.logger import get_logger

logger = get_logger(__name__)


class SaveDocxInput(BaseModel):
    content: str = Field(..., description="Markdown content to convert to DOCX.")
    filename: str = Field(..., description="Output filename without extension (e.g. 'BRD_MyProject').")
    title: str = Field(..., description="Document title shown on the cover page.")


@tool("save_docx_document", args_schema=SaveDocxInput)
def save_docx_document(content: str, filename: str, title: str) -> str:
    """
    Convert Markdown content into a professional Word document (.docx).
    Headings (# ## ###) become Word heading styles; lists become bullet points.

    Args:
        content: Markdown-formatted document content.
        filename: Output filename without extension.
        title: Document title for the cover heading.

    Returns:
        Confirmation message with saved file path.
    """
    try:
        from docx import Document
        from docx.shared import Pt, RGBColor
        from docx.enum.text import WD_ALIGN_PARAGRAPH
    except ImportError:
        return (
            "python-docx not installed. Run: pip install python-docx  "
            f"Markdown fallback: {filename}.md was saved separately."
        )

    doc = Document()

    # Cover title
    cover = doc.add_heading(title, 0)
    cover.alignment = WD_ALIGN_PARAGRAPH.CENTER

    doc.add_paragraph("")

    _parse_markdown_to_docx(doc, content)

    out_path = get_run_dir() / f"{filename}.docx"
    doc.save(str(out_path))
    logger.info("DOCX saved → %s", out_path)
    return f"DOCX document saved at: {out_path}"


def _parse_markdown_to_docx(doc, markdown: str) -> None:
    """Parse markdown line-by-line and add elements to the Word document."""
    lines = markdown.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]

        if line.startswith("#### "):
            doc.add_heading(line[5:].strip(), level=4)
        elif line.startswith("### "):
            doc.add_heading(line[4:].strip(), level=3)
        elif line.startswith("## "):
            doc.add_heading(line[3:].strip(), level=2)
        elif line.startswith("# "):
            doc.add_heading(line[2:].strip(), level=1)
        elif line.startswith("- ") or line.startswith("* "):
            doc.add_paragraph(line[2:].strip(), style="List Bullet")
        elif re.match(r"^\d+\. ", line):
            doc.add_paragraph(re.sub(r"^\d+\. ", "", line).strip(), style="List Number")
        elif line.startswith("---") or line.startswith("==="):
            doc.add_paragraph("─" * 60)
        elif line.strip() == "":
            doc.add_paragraph("")
        else:
            # Strip inline markdown bold/italic for plain paragraph
            clean = re.sub(r"\*\*(.+?)\*\*", r"\1", line)
            clean = re.sub(r"\*(.+?)\*", r"\1", clean)
            clean = re.sub(r"`(.+?)`", r"\1", clean)
            doc.add_paragraph(clean)

        i += 1
