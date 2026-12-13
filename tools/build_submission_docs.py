#!/usr/bin/env python3
"""Build .docx submission reports from the real markdown sources.

Sources (unchanged): docs/environment.md, docs/Coverage_Matrix content,
docs/ANALYSIS.md, docs/code0-reflection.md, submission/Bug_Reports_Index.md,
docs/bugs/BUG-001_safari-signin.md.
Outputs: submission/docx/*.docx, each with a title block
(title | author | date | versions) and a footer with page numbers.
Markdown tables become real Word tables; chart images are embedded.
Run: .venv/bin/python tools/build_submission_docs.py
"""
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "submission" / "docx"
TITLE_BLOCK = ("Prepared by Deepan Chandrasekaran · Date: 2026-12-13 · "
               "macOS 27.2.1 arm64 · VS Code 1.145.0 · Code0 2.3.2 (frigga.code0) · "
               "Python 3.14.3")


def new_doc(title):
    d = Document()
    for sec in d.sections:
        sec.top_margin = sec.bottom_margin = Inches(0.7)
        sec.left_margin = sec.right_margin = Inches(0.8)
    st = d.styles["Normal"]
    st.font.name = "Calibri"
    st.font.size = Pt(10.5)
    h = d.add_heading(title, level=0)
    for r in h.runs:
        r.font.color.rgb = RGBColor(0x1F, 0x3B, 0x63)
    p = d.add_paragraph(TITLE_BLOCK)
    p.runs[0].font.size = Pt(9)
    p.runs[0].font.color.rgb = RGBColor(0x59, 0x59, 0x59)
    # footer with page number field
    footer = d.sections[0].footer
    fp = footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = fp.add_run()
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    run._r.append(fld)
    fp.add_run(f" · {title} · Deepan Chandrasekaran").font.size = Pt(8)
    return d


def clean_inline(text):
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1", text)
    text = text.replace("**", "").replace("`", "")
    return re.sub(r"\s+", " ", text).strip()


def add_table(d, rows):
    ncol = max(len(r) for r in rows)
    t = d.add_table(rows=0, cols=ncol)
    t.style = "Table Grid"
    for ri, row in enumerate(rows):
        cells = t.add_row().cells
        for ci in range(ncol):
            val = clean_inline(row[ci]) if ci < len(row) else ""
            p = cells[ci].paragraphs[0]
            p.add_run(val)
            if ri == 0:
                for r in p.runs:
                    r.bold = True
    d.add_paragraph("")


def md_to_docx(src_path, title, out_name, heading_offset=0, embed=None):
    """embed: dict anchor-substring -> (image_path, caption)."""
    text = Path(src_path).read_text()
    d = new_doc(title)
    lines = text.splitlines()
    i = 0
    done_embed = set()
    while i < len(lines):
        line = lines[i]
        s = line.strip()
        if s.startswith("|") and i + 1 < len(lines) and re.match(r"\s*\|[-: |]+\|\s*$", lines[i + 1]):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            add_table(d, [rows[0]] + rows[2:])
            continue
        m = re.match(r"^(#{1,6})\s+(.*)", s)
        if m:
            lvl = min(len(m.group(1)) + heading_offset, 4)
            d.add_heading(clean_inline(m.group(2)), level=lvl)
            i += 1
            if embed:
                for key, (img, caption) in embed.items():
                    if key in s and key not in done_embed and Path(img).exists():
                        d.add_picture(str(img), width=Inches(6.2))
                        cp = d.add_paragraph(caption)
                        cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
                        done_embed.add(key)
            continue
        if s.startswith("!["):
            i += 1
            continue
        if s.startswith("---"):
            i += 1
            continue
        if s.startswith(">"):
            p = d.add_paragraph(clean_inline(s.lstrip("> ")))
            for r in p.runs:
                r.italic = True
            i += 1
            continue
        if re.match(r"^[-*]\s+", s):
            d.add_paragraph(clean_inline(re.sub(r"^[-*]\s+", "", s)), style="List Bullet")
            i += 1
            continue
        if re.match(r"^\d+\.\s+", s):
            d.add_paragraph(clean_inline(re.sub(r"^\d+\.\s+", "", s)), style="List Number")
            i += 1
            continue
        if s:
            d.add_paragraph(clean_inline(s))
        i += 1
        if embed:
            for key, (img, caption) in embed.items():
                if key in s and key not in done_embed and Path(img).exists():
                    d.add_picture(str(img), width=Inches(6.2))
                    cp = d.add_paragraph(caption)
                    cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    done_embed.add(key)
    OUT.mkdir(parents=True, exist_ok=True)
    d.save(OUT / out_name)
    return OUT / out_name


def main():
    built = []
    built.append(md_to_docx(ROOT / "docs/environment.md",
                             "Environment & Setup Report", "01_Environment_and_Setup_Report.docx"))
    built.append(md_to_docx(ROOT / "submission/Coverage_Matrix.md",
                             "Scenario Coverage Matrix", "03_Coverage_Matrix.docx"))
    built.append(md_to_docx(
        ROOT / "docs/ANALYSIS.md", "Final QA Report", "07_Final_QA_Report.docx",
        heading_offset=0,
        embed={
            "2.1 Overall and by category": (ROOT / "docs/charts/accuracy_by_category.png",
                                           "Figure: strict accuracy by category (tools/analysis.py)"),
            "2.3 Consistency across repeated runs": (ROOT / "docs/charts/consistency_per_case.png",
                                                     "Figure: per-case consistency"),
        }))
    built.append(md_to_docx(ROOT / "docs/code0-reflection.md",
                             "Code0 Usage Reflection", "06_Code0_Usage_Reflection.docx"))
    built.append(md_to_docx(ROOT / "submission/Bug_Reports_Index.md",
                             "Bug Reports — Index", "04_Bug_Reports_Index.docx"))
    built.append(md_to_docx(ROOT / "docs/bugs/BUG-001_safari-signin.md",
                             "BUG-001 (candidate, not filed)", "04_BUG-001_safari-signin.docx"))
    for b in built:
        print("built", b.relative_to(ROOT), b.stat().st_size, "bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
