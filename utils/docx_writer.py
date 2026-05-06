"""
utils/docx_writer.py
--------------------
Shared Markdown → DOCX converter used by both the save_docx_document tool
and the automatic per-agent output persistence in db/crud.py.
"""

from __future__ import annotations

import re
from pathlib import Path


def markdown_to_docx(content: str, title: str, out_path: Path) -> Path:
    """
    Convert a Markdown string to a professional .docx file.

    Args:
        content:  Markdown text (headings, bullets, numbered lists, etc.)
        title:    Cover-page title of the document.
        out_path: Full destination path including filename and .docx extension.

    Returns:
        The Path where the file was saved.

    Raises:
        ImportError: If python-docx is not installed.
    """
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    doc = Document()

    # Cover title
    cover = doc.add_heading(title, 0)
    cover.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_paragraph("")

    _parse_markdown(doc, content)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out_path))
    return out_path


def _parse_markdown(doc, markdown: str) -> None:
    """Parse Markdown line-by-line and add elements to the Word document."""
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
            # Strip inline markdown bold/italic/code
            clean = re.sub(r"\*\*(.+?)\*\*", r"\1", line)
            clean = re.sub(r"\*(.+?)\*",     r"\1", clean)
            clean = re.sub(r"`(.+?)`",        r"\1", clean)
            doc.add_paragraph(clean)

        i += 1
