"""
utils/docx_writer.py
--------------------
Advanced Markdown → styled Word document builder.

Supported elements:
  - Headings H1–H4 (styled with company colors)
  - Professional pipe tables with:
    - Alignment support (:---, :---:, ---:)
    - Navy header row with white bold text
    - Alternating row shading (Zebra stripes)
    - Auto-fit columns
  - Fenced code blocks (grey background, monospaced)
  - Inline formatting: **bold**, *italic*, `code`
  - Nested bullet lists
  - Numbered lists
  - Horizontal rules (--- / ***)
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from docx.document import Document as DocxDocument

# ─────────────────────────────────────────────────────────────────────────────
# Inline formatting
# ─────────────────────────────────────────────────────────────────────────────

def _apply_inline_fmt(para, text: str) -> None:
    """Apply bold, italic, and inline code formatting to a paragraph."""
    from docx.shared import Pt

    # Patterns for **bold**, *italic*, and `code`
    pattern = re.compile(r"(\*\*(.+?)\*\*|\*(.+?)\*|`(.+?)`)")
    last = 0
    for m in pattern.finditer(text):
        if m.start() > last:
            para.add_run(text[last : m.start()])
        
        raw = m.group(0)
        if raw.startswith("**"):
            run = para.add_run(m.group(2))
            run.bold = True
        elif raw.startswith("*"):
            run = para.add_run(m.group(3))
            run.italic = True
        else:
            run = para.add_run(m.group(4))
            run.font.name = "Courier New"
            run.font.size = Pt(10)
        last = m.end()
        
    if last < len(text):
        para.add_run(text[last:])


# ─────────────────────────────────────────────────────────────────────────────
# Background shading helpers
# ─────────────────────────────────────────────────────────────────────────────

def _set_cell_bg(cell, hex_color: str) -> None:
    """Set the background color of a table cell."""
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), hex_color)
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:val"), "clear")
    
    # Remove existing shading if any
    for existing in tcPr.findall(qn("w:shd")):
        tcPr.remove(existing)
    tcPr.append(shd)


def _set_para_bg(para, hex_color: str) -> None:
    """Set the background color of a paragraph (used for code blocks)."""
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    pPr = para._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), hex_color)
    shd.set(qn("w:val"), "clear")
    
    for existing in pPr.findall(qn("w:shd")):
        pPr.remove(existing)
    pPr.append(shd)


# ─────────────────────────────────────────────────────────────────────────────
# Block renderers
# ─────────────────────────────────────────────────────────────────────────────

def _add_md_table(doc, raw_lines: list[str]) -> None:
    """Parse a Markdown pipe table and add it to the Word document with alignment support."""
    from docx.shared import RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    rows_data: list[list[str]] = []
    alignments: list = []

    for line in raw_lines:
        stripped = line.strip()
        # Detect alignment row: |:---|:---:|---:|
        if re.match(r"^\|[\s\-:|]+\|$", stripped):
            cells = [c.strip() for c in stripped.strip("|").split("|")]
            for c in cells:
                if c.startswith(":") and c.endswith(":"):
                    alignments.append(WD_ALIGN_PARAGRAPH.CENTER)
                elif c.endswith(":"):
                    alignments.append(WD_ALIGN_PARAGRAPH.RIGHT)
                else:
                    alignments.append(WD_ALIGN_PARAGRAPH.LEFT)
            continue
            
        cells = [c.strip() for c in stripped.strip("|").split("|")]
        rows_data.append(cells)

    if not rows_data:
        return

    n_rows = len(rows_data)
    n_cols = max(len(r) for r in rows_data)
    
    # Pad alignments if missing
    while len(alignments) < n_cols:
        alignments.append(WD_ALIGN_PARAGRAPH.LEFT)

    table = doc.add_table(rows=n_rows, cols=n_cols)
    table.style = "Table Grid"
    table.autofit = True

    for r_idx, row_cells in enumerate(rows_data):
        is_header = (r_idx == 0)
        row = table.rows[r_idx]
        
        for c_idx in range(n_cols):
            cell_text = row_cells[c_idx] if c_idx < len(row_cells) else ""
            cell = row.cells[c_idx]
            
            # Clear default paragraph
            cell.text = ""
            p = cell.paragraphs[0]
            
            # Apply alignment
            p.alignment = alignments[c_idx]
            
            if is_header:
                run = p.add_run(cell_text)
                run.bold = True
                run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
                _set_cell_bg(cell, "1F3864") # Navy Blue
            else:
                _apply_inline_fmt(p, cell_text)
                # Alternating row shading
                if r_idx % 2 == 0:
                    _set_cell_bg(cell, "EBF3FB") # Very Light Blue


def _add_code_block(doc, code_lines: list[str]) -> None:
    """Add a monospaced code block with a grey background."""
    from docx.shared import Inches, Pt

    for line in code_lines:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.left_indent = Inches(0.3)
        
        # Use a non-breaking space if line is empty to keep background shading consistent
        content = line if line else " "
        run = p.add_run(content)
        run.font.name = "Courier New"
        run.font.size = Pt(9)
        _set_para_bg(p, "F2F2F2") # Light Grey


def _add_hr(doc) -> None:
    """Add a horizontal rule (bottom border on a paragraph)."""
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Pt

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(6)
    
    pPr = p._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "6") # 3/4 pt
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), "2E74B5") # Blue accent
    pBdr.append(bottom)
    pPr.append(pBdr)


# ─────────────────────────────────────────────────────────────────────────────
# Style Configuration
# ─────────────────────────────────────────────────────────────────────────────

def _configure_doc_styles(doc) -> None:
    """Configure base fonts and heading styles."""
    from docx.shared import Pt, RGBColor

    # Normal text
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(11)

    # Headings
    styles_config = [
        ("Heading 1", 16, "1F3864"), # Dark Navy
        ("Heading 2", 14, "2E74B5"), # Medium Blue
        ("Heading 3", 12, "2E74B5"), # Medium Blue
        ("Heading 4", 11, "333333"), # Dark Grey
    ]
    
    for name, size, hex_col in styles_config:
        if name not in doc.styles:
            continue
        s = doc.styles[name]
        s.font.name = "Calibri"
        s.font.size = Pt(size)
        s.font.bold = True
        r = int(hex_col[0:2], 16)
        g = int(hex_col[2:4], 16)
        b = int(hex_col[4:6], 16)
        s.font.color.rgb = RGBColor(r, g, b)


# ─────────────────────────────────────────────────────────────────────────────
# Main Entry Point
# ─────────────────────────────────────────────────────────────────────────────

def markdown_to_docx(content: str, title: str, out_path: Path) -> Path:
    """
    Convert a Markdown string to a professional .docx file.
    
    This function handles the full lifecycle: document creation, styling,
    parsing, and saving.
    """
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Cm

    doc = Document()
    
    # Page margins
    for section in doc.sections:
        section.top_margin = Cm(2.5)
        section.bottom_margin = Cm(2.5)
        section.left_margin = Cm(2.5)
        section.right_margin = Cm(2.5)

    _configure_doc_styles(doc)

    # 1. Cover Title
    cover = doc.add_heading(title, 0)
    cover.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_paragraph("") # Spacer

    # 2. Parse Content
    lines = content.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        # Horizontal Rule
        if re.match(r"^-{3,}$", stripped) or re.match(r"^\*{3,}$", stripped):
            _add_hr(doc)
            i += 1
            continue

        # Code Block
        if stripped.startswith("```"):
            i += 1
            code_lines = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            if code_lines:
                _add_code_block(doc, code_lines)
            i += 1
            continue

        # Table
        if stripped.startswith("|"):
            tbl_lines = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                tbl_lines.append(lines[i])
                i += 1
            _add_md_table(doc, tbl_lines)
            doc.add_paragraph() # Spacer after table
            continue

        # Heading
        heading_m = re.match(r"^(#{1,6})\s+(.+)$", line)
        if heading_m:
            level = len(heading_m.group(1))
            # Word only has styles for Heading 1-9, but we cap at 4 for visuals
            style_level = min(level, 4)
            p = doc.add_heading("", level=style_level)
            _apply_inline_fmt(p, heading_m.group(2).strip())
            i += 1
            continue

        # Bullet List
        bullet_m = re.match(r"^(\s*)[-*+]\s+(.+)$", line)
        if bullet_m:
            # Basic indentation support
            indent = len(bullet_m.group(1)) // 2
            style = "List Bullet"
            if indent > 0:
                style = f"List Bullet {indent + 1}"
            
            # Fallback if specific indented style doesn't exist
            if style not in doc.styles:
                style = "List Bullet"
                
            p = doc.add_paragraph(style=style)
            _apply_inline_fmt(p, bullet_m.group(2))
            i += 1
            continue

        # Numbered List
        num_m = re.match(r"^\d+\.\s+(.+)$", stripped)
        if num_m:
            p = doc.add_paragraph(style="List Number")
            _apply_inline_fmt(p, num_m.group(1))
            i += 1
            continue

        # Regular Paragraph
        p = doc.add_paragraph()
        _apply_inline_fmt(p, stripped)
        i += 1

    # 3. Save
    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out_path))
    return out_path
