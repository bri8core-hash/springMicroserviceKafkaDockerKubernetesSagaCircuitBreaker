#!/usr/bin/env python3
"""Build docs/Readme.docx - the complete design & implementation guide.

Run from the repository root:

    E:\\software\\python14\\python.exe scripts\\make-readme-docx.py

The five diagrams are PNGs rendered from docs/diagrams/*.html by
docs/diagrams/render.ps1 (headless Chrome, 2x scale).
"""
from pathlib import Path

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
DIAGRAMS = ROOT / "docs" / "diagrams"
OUT = ROOT / "docs" / "Readme.docx"

NAVY = "10243A"
BLUE = "1D4ED8"
TEAL = "0F766E"
AMBER = "B45309"
RED = "B91C1C"
GREEN = "15803D"
SLATE = "334155"
MUTED = "54677B"
BORDER = "D5DDE5"
ZEBRA = "F6F9FC"

BODY_FONT = "Calibri"
MONO = "Cascadia Mono"


# --------------------------------------------------------------------------- xml helpers
def el(tag, **attrs):
    node = OxmlElement(tag)
    for key, value in attrs.items():
        node.set(qn(key), str(value))
    return node


def cell_bg(cell, fill):
    cell._tc.get_or_add_tcPr().append(
        el("w:shd", **{"w:val": "clear", "w:color": "auto", "w:fill": fill}))


def para_bg(paragraph, fill):
    paragraph._p.get_or_add_pPr().append(
        el("w:shd", **{"w:val": "clear", "w:color": "auto", "w:fill": fill}))


def cell_margins(cell, top=0.10, left=0.16, bottom=0.10, right=0.16):
    tc_pr = cell._tc.get_or_add_tcPr()
    margins = el("w:tcMar")
    for edge, value in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        margins.append(el(f"w:{edge}", **{"w:w": int(value * 567), "w:type": "dxa"}))
    tc_pr.append(margins)


def table_borders(table, color=BORDER, size=4, inside=True):
    tbl_pr = table._tbl.tblPr
    borders = el("w:tblBorders")
    edges = ["top", "left", "bottom", "right"]
    if inside:
        edges += ["insideH", "insideV"]
    for edge in edges:
        borders.append(el(f"w:{edge}", **{
            "w:val": "single", "w:sz": size, "w:space": 0, "w:color": color}))
    tbl_pr.append(borders)


def table_layout_fixed(table):
    tbl_pr = table._tbl.tblPr
    tbl_pr.append(el("w:tblLayout", **{"w:type": "fixed"}))


def set_widths(table, widths_cm):
    table.autofit = False
    table_layout_fixed(table)
    for row in table.rows:
        for idx, width in enumerate(widths_cm):
            row.cells[idx].width = Cm(width)
    for idx, width in enumerate(widths_cm):
        table.columns[idx].width = Cm(width)


def repeat_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    tr_pr.append(el("w:tblHeader", **{"w:val": "true"}))
    tr_pr.append(el("w:cantSplit", **{"w:val": "true"}))


def no_split(row):
    row._tr.get_or_add_trPr().append(el("w:cantSplit", **{"w:val": "true"}))


def row_height(row, cm):
    tr_pr = row._tr.get_or_add_trPr()
    tr_pr.append(el("w:trHeight", **{"w:val": int(cm * 567), "w:hRule": "atLeast"}))


# --------------------------------------------------------------------------- text helpers
def style_font(style, name, size, bold=None, color=None, italic=None):
    style.font.name = name
    style.font.size = Pt(size)
    if bold is not None:
        style.font.bold = bold
    if italic is not None:
        style.font.italic = italic
    if color:
        style.font.color.rgb = RGBColor.from_string(color)
    r_pr = style.element.get_or_add_rPr()
    r_fonts = r_pr.find(qn("w:rFonts"))
    if r_fonts is None:
        r_fonts = el("w:rFonts")
        r_pr.append(r_fonts)
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        r_fonts.set(qn(attr), name)


def setup_styles(doc):
    normal = doc.styles["Normal"]
    style_font(normal, BODY_FONT, 10.5, color="1F2937")
    normal.paragraph_format.line_spacing = 1.13
    normal.paragraph_format.space_after = Pt(5)

    for name, size, color, before, after in (
            ("Heading 1", 19, NAVY, 0, 10),
            ("Heading 2", 13.5, BLUE, 12, 5),
            ("Heading 3", 11, SLATE, 9, 3)):
        style = doc.styles[name]
        style_font(style, BODY_FONT, size, bold=True, color=color)
        pf = style.paragraph_format
        pf.space_before = Pt(before)
        pf.space_after = Pt(after)
        pf.keep_with_next = True
        if name == "Heading 1":
            pf.page_break_before = True
            p_pr = style.element.get_or_add_pPr()
            borders = el("w:pBdr")
            borders.append(el("w:bottom", **{
                "w:val": "single", "w:sz": 12, "w:space": 6, "w:color": BLUE}))
            p_pr.append(borders)

    for name in ("List Bullet", "List Number"):
        style = doc.styles[name]
        style_font(style, BODY_FONT, 10.5, color="1F2937")
        style.paragraph_format.space_after = Pt(2)
        style.paragraph_format.line_spacing = 1.08


def h1(doc, text):
    return doc.add_heading(text, level=1)


def h2(doc, text):
    return doc.add_heading(text, level=2)


def h3(doc, text):
    return doc.add_heading(text, level=3)


def para(doc, text="", size=None, bold=False, italic=False, color=None,
         align=None, space_after=None, space_before=None, keep_next=False):
    p = doc.add_paragraph()
    run = p.add_run(text)
    if size:
        run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if color:
        run.font.color.rgb = RGBColor.from_string(color)
    if align is not None:
        p.alignment = align
    if space_after is not None:
        p.paragraph_format.space_after = Pt(space_after)
    if space_before is not None:
        p.paragraph_format.space_before = Pt(space_before)
    if keep_next:
        p.paragraph_format.keep_with_next = True
    return p


def lead(doc, title, text):
    """Paragraph with a bold lead-in."""
    p = doc.add_paragraph()
    p.add_run(title).bold = True
    p.add_run(text)
    return p


def bullet(doc, text, lead_text=None):
    p = doc.add_paragraph(style="List Bullet")
    if lead_text:
        p.add_run(lead_text).bold = True
    p.add_run(text)
    return p


def code(doc, text, size=8.1):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.left_indent = Cm(0.18)
    pf.right_indent = Cm(0.12)
    pf.space_before = Pt(3)
    pf.space_after = Pt(8)
    pf.line_spacing = 1.0
    p_pr = p._p.get_or_add_pPr()
    p_pr.append(el("w:shd", **{"w:val": "clear", "w:color": "auto", "w:fill": "F4F6F9"}))
    borders = el("w:pBdr")
    for edge in ("top", "left", "bottom", "right"):
        borders.append(el(f"w:{edge}", **{
            "w:val": "single", "w:sz": 4, "w:space": 4, "w:color": "DCE4EC"}))
    p_pr.append(borders)
    run = p.add_run(text.strip("\n"))
    run.font.name = MONO
    run.font.size = Pt(size)
    run.font.color.rgb = RGBColor.from_string(SLATE)
    run._r.get_or_add_rPr().append(el("w:rFonts", **{
        "w:ascii": MONO, "w:hAnsi": MONO, "w:cs": MONO}))
    return p


def table(doc, headers, rows, widths, font=8.6, header_fill=NAVY,
          zebra=True, first_col_bold=False, center_cols=(), header_font=8.6):
    cols = len(widths)
    table_obj = doc.add_table(rows=1, cols=cols)
    table_obj.alignment = WD_TABLE_ALIGNMENT.CENTER
    table_obj.style = "Table Grid"
    set_widths(table_obj, widths)
    table_borders(table_obj)

    head = table_obj.rows[0]
    repeat_header(head)
    for idx, text in enumerate(headers):
        cell = head.cells[idx]
        cell_bg(cell, header_fill)
        cell_margins(cell)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        if idx in center_cols:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(str(text))
        run.bold = True
        run.font.size = Pt(header_font)
        run.font.color.rgb = RGBColor.from_string("FFFFFF")

    for r_idx, values in enumerate(rows):
        row = table_obj.add_row()
        no_split(row)
        for c_idx, value in enumerate(values):
            cell = row.cells[c_idx]
            cell_margins(cell)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            if zebra and r_idx % 2 == 1:
                cell_bg(cell, ZEBRA)
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.02
            if c_idx in center_cols:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run(str(value))
            run.font.size = Pt(font)
            if first_col_bold and c_idx == 0:
                run.bold = True

    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return table_obj


def callout(doc, kind, title, text):
    palette = {
        "info": (BLUE, "EAF1FE"),
        "warn": (AMBER, "FFF6E5"),
        "success": (GREEN, "EAFAF0"),
        "danger": (RED, "FDECEB"),
        "note": (SLATE, "EEF2F7"),
    }[kind]
    accent, fill = palette
    box = doc.add_table(rows=1, cols=1)
    box.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_widths(box, [17.0])
    cell = box.rows[0].cells[0]
    cell_bg(cell, fill)
    cell_margins(cell, top=0.14, bottom=0.14, left=0.24, right=0.2)
    tc_pr = cell._tc.get_or_add_tcPr()
    borders = el("w:tcBorders")
    borders.append(el("w:left", **{
        "w:val": "single", "w:sz": 24, "w:space": 0, "w:color": accent}))
    for edge in ("top", "bottom", "right"):
        borders.append(el(f"w:{edge}", **{
            "w:val": "single", "w:sz": 2, "w:space": 0, "w:color": fill}))
    tc_pr.append(borders)
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(1)
    run = p.add_run(title)
    run.bold = True
    run.font.size = Pt(9.3)
    run.font.color.rgb = RGBColor.from_string(accent)
    p2 = cell.add_paragraph()
    p2.paragraph_format.space_after = Pt(0)
    p2.paragraph_format.line_spacing = 1.06
    r2 = p2.add_run(text)
    r2.font.size = Pt(9.1)
    r2.font.color.rgb = RGBColor.from_string("334155")
    doc.add_paragraph().paragraph_format.space_after = Pt(1)


def figure(doc, filename, caption, width_cm=16.4):
    path = DIAGRAMS / filename
    if not path.exists():
        raise SystemExit(f"missing diagram: {path} (run docs/diagrams/render.ps1)")
    doc.add_picture(str(path), width=Cm(width_cm))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.paragraphs[-1].paragraph_format.space_before = Pt(4)
    doc.paragraphs[-1].paragraph_format.space_after = Pt(2)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(10)
    run = p.add_run(caption)
    run.italic = True
    run.font.size = Pt(8.6)
    run.font.color.rgb = RGBColor.from_string(MUTED)


def add_field(paragraph, instruction, placeholder=""):
    def run_with(node):
        r = paragraph.add_run()
        r._r.append(node)
        return r

    run_with(el("w:fldChar", **{"w:fldCharType": "begin"}))
    instr = el("w:instrText")
    instr.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    instr.text = instruction
    run_with(instr)
    run_with(el("w:fldChar", **{"w:fldCharType": "separate"}))
    paragraph.add_run(placeholder)
    run_with(el("w:fldChar", **{"w:fldCharType": "end"}))


def page_field(paragraph):
    paragraph.add_run("Page ")
    add_field(paragraph, "PAGE", "1")
    paragraph.add_run(" of ")
    add_field(paragraph, "NUMPAGES", "1")


# --------------------------------------------------------------------------- document frame
def setup_page(doc):
    section = doc.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.0)
    section.bottom_margin = Cm(1.9)
    section.left_margin = Cm(2.0)
    section.right_margin = Cm(2.0)
    section.header_distance = Cm(0.9)
    section.footer_distance = Cm(0.9)
    section.different_first_page_header_footer = True

    header = section.header
    hp = header.paragraphs[0]
    hp.paragraph_format.tab_stops.add_tab_stop(Cm(17.0), WD_TAB_ALIGNMENT.RIGHT)
    left = hp.add_run("Bank Front Office MVP")
    left.bold = True
    left.font.size = Pt(8)
    left.font.color.rgb = RGBColor.from_string(NAVY)
    hp.add_run("\t")
    right = hp.add_run("Design & Implementation Guide  ·  v1.0")
    right.font.size = Pt(8)
    right.font.color.rgb = RGBColor.from_string(MUTED)
    hp_p = hp._p.get_or_add_pPr()
    borders = el("w:pBdr")
    borders.append(el("w:bottom", **{
        "w:val": "single", "w:sz": 4, "w:space": 4, "w:color": BORDER}))
    hp_p.append(borders)

    footer = section.footer
    fp = footer.paragraphs[0]
    fp.paragraph_format.tab_stops.add_tab_stop(Cm(17.0), WD_TAB_ALIGNMENT.RIGHT)
    fl = fp.add_run("Internal engineering document · generated from the verified repository")
    fl.font.size = Pt(7.8)
    fl.font.color.rgb = RGBColor.from_string(MUTED)
    fp.add_run("\t")
    page_field(fp)
    for run in fp.runs:
        run.font.size = Pt(7.8)
        run.font.color.rgb = RGBColor.from_string(MUTED)


def heading_plain(doc, text, size=22, space_before=0):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(8)
    run = p.add_run(text)
    run.bold = True
    run.font.size = Pt(size)
    run.font.color.rgb = RGBColor.from_string(NAVY)
    return p


def cover(doc):
    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_after = Pt(18)

    band = doc.add_table(rows=1, cols=1)
    band.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_widths(band, [17.0])
    row_height(band.rows[0], 9.6)
    cell = band.rows[0].cells[0]
    cell_bg(cell, NAVY)
    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    cell_margins(cell, top=0.9, bottom=0.9, left=0.9, right=0.9)

    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(14)
    run = p.add_run("BANK FRONT OFFICE")
    run.bold = True
    run.font.size = Pt(13)
    run.font.color.rgb = RGBColor.from_string("93C5FD")
    run.font.name = BODY_FONT

    p2 = cell.add_paragraph()
    p2.paragraph_format.space_after = Pt(14)
    p2.paragraph_format.line_spacing = 0.95
    t = p2.add_run("MVP Reference\nImplementation")
    t.bold = True
    t.font.size = Pt(34)
    t.font.color.rgb = RGBColor.from_string("FFFFFF")

    p3 = cell.add_paragraph()
    p3.paragraph_format.space_after = Pt(18)
    p3.paragraph_format.line_spacing = 1.1
    s = p3.add_run("Two Spring Boot services, Kafka SAGA, JWT-secured\n"
                   "Angular front end and MySQL persistence")
    s.font.size = Pt(14.5)
    s.font.color.rgb = RGBColor.from_string("CBD5E1")

    p4 = cell.add_paragraph()
    p4.paragraph_format.space_after = Pt(0)
    k = p4.add_run("REQUIREMENTS  ·  ARCHITECTURE  ·  IMPLEMENTATION  ·  TESTING  ·  DEPLOYMENT")
    k.bold = True
    k.font.size = Pt(8.5)
    k.font.color.rgb = RGBColor.from_string("93C5FD")

    accent = doc.add_table(rows=1, cols=1)
    accent.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_widths(accent, [17.0])
    row_height(accent.rows[0], 0.18)
    cell_bg(accent.rows[0].cells[0], BLUE)

    doc.add_paragraph().paragraph_format.space_after = Pt(16)

    abstract = doc.add_paragraph()
    abstract.paragraph_format.space_after = Pt(16)
    abstract.paragraph_format.line_spacing = 1.2
    run = abstract.add_run(
        "This document is the complete engineering record of the Bank Front Office MVP: what was "
        "required, how the system is designed, how each module is implemented, how it was tested and "
        "how it is deployed and run. It is written to be read alongside the source tree and the "
        "detailed Markdown chapters in docs/.")
    run.font.size = Pt(10.5)
    run.font.color.rgb = RGBColor.from_string(SLATE)

    meta = doc.add_table(rows=0, cols=2)
    meta.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_widths(meta, [4.6, 12.4])
    table_borders(meta, color=BORDER, size=4, inside=True)
    details = [
        ("Document", "Readme.docx — design and implementation guide"),
        ("Version / status", "1.0.0 · final, verified on the development machine"),
        ("Date", "7 December 2026"),
        ("Stack", "Java 21 · Spring Boot 3.3.5 · Angular 19 · Kafka 3.9 · MySQL 8.4"),
        ("Repository", "java-projects/springMsKafkaDocker"),
        ("Audience", "Engineers reviewing, running or extending the MVP"),
    ]
    for label, value in details:
        row = meta.add_row()
        no_split(row)
        label_cell, value_cell = row.cells
        cell_bg(label_cell, "F1F5F9")
        cell_margins(label_cell)
        cell_margins(value_cell)
        lp = label_cell.paragraphs[0]
        lp.paragraph_format.space_after = Pt(0)
        lr = lp.add_run(label)
        lr.bold = True
        lr.font.size = Pt(8.8)
        lr.font.color.rgb = RGBColor.from_string(NAVY)
        vp = value_cell.paragraphs[0]
        vp.paragraph_format.space_after = Pt(0)
        vr = vp.add_run(value)
        vr.font.size = Pt(8.8)
        vr.font.color.rgb = RGBColor.from_string(SLATE)


def document_control(doc):
    heading_plain(doc, "Document control", size=20)

    para(doc, "Revision history", size=11, bold=True, color=NAVY, space_before=4, space_after=4)
    table(doc,
          ["Version", "Date", "Author", "Change"],
          [["0.1", "Jan 2026", "Engineering", "Architecture, code, tests and Markdown chapters."],
           ["1.0", "Dec 2026", "Engineering",
            "Consolidated Word edition; five generated diagrams; verified test and deployment evidence."]],
          [1.8, 2.4, 3.0, 9.8], center_cols=(0, 1))

    para(doc, "How to read this document", size=11, bold=True, color=NAVY,
         space_before=2, space_after=4)
    para(doc,
         "Chapters 1–2 state the problem and trace every requirement to an implementation and a test. "
         "Chapters 3–8 are the design: architecture, components, data, SAGA, security and resilience. "
         "Chapters 9–11 cover how the code was built, how it was verified and how it is deployed. "
         "Chapter 12 is the step-by-step local runbook; chapter 13 is the troubleshooting table; the "
         "appendices are reference material. Every chapter maps to a longer Markdown file in docs/.")
    table(doc,
          ["Chapter", "Focus", "Primary source"],
          [["1–2", "Overview, functional and non-functional requirements", "README.md, docs/01"],
           ["3–4", "System architecture, module and component design", "docs/01"],
           ["5–8", "Data, SAGA, security, resilience", "docs/04–07"],
           ["9–11", "Implementation, testing, deployment", "docs/08–10"],
           ["12–13", "Runbook and troubleshooting", "docs/02, docs/12"],
           ["14", "API, error codes, seed data, configuration, glossary", "docs/03, docs/04"]],
          [2.0, 9.6, 5.4], center_cols=(0,))

    callout(doc, "info", "Verification stamp",
            "The final backend build (mvn -B clean verify) completed with BUILD SUCCESS: 43 unit tests, "
            "15 integration tests and JaCoCo reports. The front end passed 8/8 Karma specs and a "
            "production build. The full stack was run locally with MySQL, Kafka 3.9.1 KRaft and four "
            "JVMs, including happy-path and compensation smoke tests. Docker/Kubernetes assets are "
            "complete but were not executed because no Docker engine was available on the build machine.")

    para(doc, "Conventions", size=11, bold=True, color=NAVY, space_before=2, space_after=4)
    bullet(doc, " commands are shown for Windows PowerShell first; bash equivalents follow where useful.",
           "Shell:")
    bullet(doc, " all paths are relative to java-projects/springMsKafkaDocker unless stated otherwise.",
           "Paths:")
    bullet(doc, " ports 8080 (gateway), 8081 (account), 8082 (payment), 8090 (clearing), "
                "9092 (Kafka), 3306 (MySQL) and 4200 (UI) are used throughout.", "Ports:")
    bullet(doc, " “verified” means executed on the development machine and recorded in this document; "
                "“provided” means complete but not executed here (Docker and Kubernetes).", "Status:")


def contents(doc):
    doc.add_page_break()
    heading_plain(doc, "Contents", size=20)
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(6)
    add_field(p, 'TOC \\o "1-2" \\h \\z \\u',
              "Right-click here and choose Update Field to build the table of contents.")
    note = doc.add_paragraph()
    note.paragraph_format.space_after = Pt(10)
    r = note.add_run("If the contents look empty or page numbers are stale, press Ctrl+A then F9 "
                     "(Word asks whether to update the whole table).")
    r.italic = True
    r.font.size = Pt(8.4)
    r.font.color.rgb = RGBColor.from_string(MUTED)

    para(doc, "Figures", size=12, bold=True, color=NAVY, space_before=6, space_after=4)
    table(doc,
          ["Figure", "Title"],
          [["1", "System context and runtime architecture"],
           ["2", "Component design of the two business services"],
           ["3", "SAGA sequence — success and compensation paths"],
           ["4", "Transfer state machine"],
           ["5", "Deployment topology (Docker Compose / Kubernetes)"],
           ["—", "Tables 1–19 are numbered implicitly by chapter; captions are not repeated."]],
          [1.6, 15.4], center_cols=(0,), zebra=True)

    callout(doc, "note", "Document map",
            "The Word document is the narrative edition. The Markdown chapters under docs/ remain the "
            "canonical, linkable reference and go deeper on every topic (especially configuration and "
            "troubleshooting). The diagrams in docs/diagrams/ are generated sources: edit the Python "
            "script, re-render, then rebuild this document.")


# =========================================================================== 1 introduction
def chapter_intro(doc):
    h1(doc, "1. Introduction")

    h2(doc, "1.1 Purpose")
    para(doc,
         "This document describes the design, implementation, verification and operation of a bank "
         "branch front-office MVP. It is both a design document and a delivery record: every important "
         "statement is tied to code, a test or an observed run, and the places where the build machine "
         "could not verify something are called out explicitly rather than hidden.")
    para(doc,
         "The document is intended for engineers who need to review the architecture, reproduce the "
         "build, run the demo, extend the system, or judge how well the original brief was met. It "
         "assumes familiarity with Java, Spring Boot and Angular, but not with this codebase.")

    h2(doc, "1.2 Product overview")
    para(doc,
         "The application models the day-to-day work of a bank branch. A teller signs in, searches for "
         "customers, opens accounts, takes deposits and withdrawals, and initiates transfers. A manager "
         "additionally freezes or closes accounts and can see the whole payment journal. Transfers to "
         "another bank are handed to an external clearing house; because that third party can reject or "
         "time out, the money movement is modelled as a SAGA that either completes or compensates.")
    para(doc, "The product has three kinds of actor:")
    bullet(doc, " sign in, manage customers and accounts, move cash, initiate transfers, follow the "
                "SAGA timeline and inspect payments.", "Teller:")
    bullet(doc, " everything a teller can do, plus account lifecycle changes, customer activation and "
                "the full payment statistics.", "Manager:")
    bullet(doc, " unrestricted access, including the same management operations and actuator details.",
           "Administrator:")
    para(doc,
         "The system is deliberately small in domain surface but complete in the engineering concerns "
         "the brief asked for: two independently deployable business services, synchronous Feign calls, "
         "asynchronous Kafka messaging, MySQL persistence with local transactions, a SAGA with "
         "compensation, Resilience4j circuit breaking, a JWT-secured Angular front end, deterministic "
         "tests with the external service mocked, and Docker/Kubernetes assets.")

    h2(doc, "1.3 Project at a glance")
    table(doc,
          ["Dimension", "Result"],
          [["Business services", "account-service (:8081) and payment-service (:8082) — exactly two"],
           ["Supporting runtime", "api-gateway (:8080), external clearing simulator (:8090), Angular SPA"],
           ["Synchronous calls", "Feign for account → payment payment view and payment → clearing house"],
           ["Asynchronous backbone", "Kafka 3.9 KRaft, topic bank.saga.events (3 partitions) + .dlt"],
           ["Persistence", "MySQL 8.4, two schemas, Flyway migrations, H2 only in tests"],
           ["Consistency", "SAGA choreography, transactional outbox, inbox dedupe, status-guarded states"],
           ["Resilience", "Resilience4j circuit breakers + retry; degradable payment view"],
           ["Security", "HS256 JWT issued by account-service, validated at the gateway and in each service"],
           ["Backend tests", "43 unit tests + 15 integration tests, all green in mvn -B clean verify"],
           ["Frontend tests", "8/8 Karma/Jasmine specs, production build succeeds"],
           ["Deployment assets", "Multi-stage Dockerfiles, compose topology, kustomize Kubernetes manifests"],
           ["Deliverable", "Source tree, docs/ (12 chapters + this guide), packaging scripts, zip"]],
          [4.4, 12.6], first_col_bold=True)

    h2(doc, "1.4 Scope")
    para(doc, "In scope:")
    bullet(doc, "customer and account lifecycle, cash deposits/withdrawals and a persisted ledger;")
    bullet(doc, "internal and external transfers with validation, limits and HTTP idempotency;")
    bullet(doc, "SAGA-based settlement with explicit compensation and audit trail;")
    bullet(doc, "JWT authentication and role-based authorisation end to end;")
    bullet(doc, "deterministic failures from a fake external clearing house for demos and tests;")
    bullet(doc, "unit, HTTP integration, external-service integration and front-end tests;")
    bullet(doc, "Docker Compose and Kubernetes deployment assets;")
    bullet(doc, "this document, the twelve Markdown chapters and a reproducible zip.")
    para(doc, "Out of scope (deliberately):")
    bullet(doc, "real core-banking integration, interest, fees, statements, loans or cards;")
    bullet(doc, "multi-currency FX, SWIFT/ISO 20022 messages and regulatory reporting;")
    bullet(doc, "customer self-service or mobile channels — this is a staff-facing front office;")
    bullet(doc, "production identity provider, refresh tokens, MFA, key rotation and secret management;")
    bullet(doc, "high availability, multi-region Kafka, database replication and real observability stack;")
    bullet(doc, "automated DLT replay, bulk operations and reporting exports.")

    h2(doc, "1.5 What “done” meant")
    para(doc,
         "The brief asked for a runnable MVP with specific technologies. The project was treated as done "
         "only when the reactor built from clean, all tests passed, the Angular app built, the full "
         "stack ran on the machine, and both the happy path and a forced compensation were observed end "
         "to end. The verification evidence is in chapters 10 and 12. Docker and Kubernetes were "
         "explicitly tracked as assets that could not be executed here.")


# =========================================================================== 2 requirements
def chapter_requirements(doc):
    h1(doc, "2. Requirements and traceability")

    h2(doc, "2.1 Functional requirements")
    para(doc,
         "Each requirement from the brief is mapped to the code that implements it and to the evidence "
         "that it works. “Verified” means a test or a recorded run; “provided” means the asset exists "
         "but could not be executed on this machine.")
    table(doc,
          ["ID", "Requirement", "Implementation", "Verification"],
          [["FR-01", "Customer and account management",
            "CustomerController, AccountController, CustomerService, AccountService; Angular customers "
            "and accounts pages", "AccountApiIT create/open flow; unit tests; local UI run"],
           ["FR-02", "Cash deposits and withdrawals with a ledger",
            "AccountService.deposit/withdraw, AccountTransaction, TransactionType; ledger tab in the UI",
            "BankAccountTest, AccountApiIT deposit; local run"],
           ["FR-03", "Transfer initiation with validation, limits and idempotency",
            "TransferService, CreateTransferRequest, Transfer entity, Idempotency-Key unique index",
            "TransferServiceTest (4), AccountApiIT, smoke test"],
           ["FR-04", "Exactly two business microservices",
            "account-service and payment-service; gateway and clearing simulator are infrastructure/test "
            "doubles", "module layout; chapter 3"],
           ["FR-05", "Synchronous inter-service communication with Feign",
            "PaymentQueryClient (account → payment); ClearingGateway (payment → clearing)",
            "PaymentClearingIT with WireMock; gateway IT"],
           ["FR-06", "Angular front end secured with JWT",
            "Angular 19 standalone app, AuthService, functional guard, HTTP interceptor, login page",
            "8 Karma specs; manual login and role checks"],
           ["FR-07", "Bean validation and centralised exception handling",
            "jakarta.validation on requests, @RestControllerAdvice, shared ApiError envelope",
            "AccountApiIT validation and 401/404 cases"],
           ["FR-08", "Kafka messaging between services",
            "Transactional outbox, @KafkaListener, inbox, bank.saga.events and .dlt",
            "Outbox/inbox unit tests; end-to-end smoke run"],
           ["FR-09", "MySQL persistence",
            "Spring Data JPA, Hibernate 6, Flyway V1, schemas bank_accounts and bank_payments",
            "H2 integration tests; MySQL local run; schema chapter"],
           ["FR-10", "Local transactions and correct boundaries",
            "@Transactional on debit/outbox and outcome/inbox pairs; clearing call outside the transaction",
            "TransferServiceTest, PaymentStateServiceTest; chapter 6"],
           ["FR-11", "SAGA pattern with compensation",
            "Kafka choreography; FUNDS_DEBITED → PAYMENT_COMPLETED|PAYMENT_FAILED; COMPENSATING and "
            "COMPENSATED states", "TransferSagaServiceTest (5); smoke compensation runs"],
           ["FR-12", "Resilience4j circuit breaker",
            "clearingService and paymentQuery circuit breakers, retry only for transient clearing errors",
            "PaymentClearingIT breaker test; account degradation path"],
           ["FR-13", "JUnit unit and integration tests, external service mocked",
            "JUnit 5, AssertJ, Mockito, H2, WireMock 3.9.1, MockWebServer",
            "43 unit + 15 integration tests, BUILD SUCCESS"],
           ["FR-14", "Docker and Kubernetes assets",
            "docker/Dockerfile.service, frontend/Dockerfile, docker-compose.yml, k8s/*.yaml",
            "syntax review and config diff only — engine unavailable (provided)"],
           ["FR-15", "Documentation, runnable locally, packaged zip",
            "README.md, docs/01–12, this document, scripts/package.ps1|sh",
            "verified local run (chapter 12); zip produced"]],
          [1.3, 4.4, 6.6, 4.7], center_cols=(0,), font=8.2)

    h2(doc, "2.2 Non-functional requirements")
    table(doc,
          ["ID", "Quality", "Target and how it is met"],
          [["NFR-01", "Runnable locally",
            "One machine, no cloud: JDK 21, Maven, Node, MySQL, Kafka. Scripts and this runbook start "
            "everything; verified end to end."],
           ["NFR-02", "Reproducible tests",
            "mvn verify needs no Docker, broker or database server: H2 in MySQL mode, WireMock and "
            "MockWebServer. This keeps CI cheap and deterministic."],
           ["NFR-03", "Security",
            "JWT on every request except login/health; role checks at the gateway and with "
            "@PreAuthorize in services; BCrypt passwords; no secrets in logs."],
           ["NFR-04", "Resilience and degradation",
            "Circuit breakers protect the clearing call and the payment view; retries only for transient "
            "errors; a down payment-service degrades one panel, not the transfer screen."],
           ["NFR-05", "Data integrity",
            "Money is BigDecimal with scale 2 and HALF_EVEN; row locks on debit; optimistic versions on "
            "state changes; unique constraints for idempotency and inbox."],
           ["NFR-06", "Observability",
            "Correlation id in every log line and error body; actuator health, metrics, Prometheus; "
            "outbox attempts and last_error visible in the database."],
           ["NFR-07", "Maintainability",
            "Shared contract module, constructor injection, small services, explicit state machines, "
            "consistent error codes, 12 focused docs."],
           ["NFR-08", "Portability",
            "No Eureka or configuration server; every dependency is an environment variable. Runs on "
            "Windows, Linux and in containers."],
           ["NFR-09", "Performance (interactive)",
            "Synchronous API calls are local database work; settlement is asynchronous, so the UI "
            "returns immediately after the debit. No throughput target was set for the MVP."],
           ["NFR-10", "Usability",
            "A single-page app with a coherent design system, visible SAGA timeline, human-readable "
            "errors and demo shortcuts for forcing compensation."]],
          [1.5, 3.4, 12.1], center_cols=(0,), font=8.4)

    h2(doc, "2.3 Constraints and assumptions")
    bullet(doc, "the development machine is Windows with software under E:\\software\\Java; every step "
                "has a macOS/Linux equivalent and the scripts ship in both PowerShell and bash.",
           "Environment:")
    bullet(doc, "Docker Desktop was installed but its engine was not running, and the XAMPP MySQL is "
                "actually MariaDB with corrupt grant tables. The app therefore ran on host JVMs against "
                "MariaDB as root with an empty password; this is documented as a workaround, not a "
                "recommended production configuration.", "Build machine:")
    bullet(doc, "no service registry and no config server. Service URLs and secrets are environment "
                "variables with development defaults, which keeps the demo startable with zero "
                "configuration.", "Architecture:")
    bullet(doc, "the clearing house is simulated by a small Spring Boot app in this repository. It "
                "implements deterministic hooks so compensation can be demonstrated without randomness.",
           "External dependency:")
    bullet(doc, "the project targets Java 21 and Spring Boot 3.3.x. Upgrading Spring Cloud or Angular "
                "may require small configuration changes, but the domain code is version-neutral.",
           "Versions:")

    h2(doc, "2.4 Acceptance scenarios")
    para(doc, "The MVP was accepted against four scenarios, all executed on the local stack:")
    table(doc,
          ["Scenario", "Input", "Expected and observed"],
          [["Happy path", "Transfer 125.00 from 1000000001 to 1000000002",
            "201 DEBITED → COMPLETED; payment SUCCESS, attempts 1, clearing reference stored."],
           ["Business rejection", "Transfer to account 9999990000 (ends 0000)",
            "Clearing 422 → payment FAILED immediately → transfer COMPENSATED; source balance restored."],
           ["Transient failure", "Beneficiary name contains “TIMEOUT”",
            "504, three attempts with backoff, breaker opens, PAYMENT_FAILED → COMPENSATED; balance "
            "restored after ≈18 s."],
           ["Protection", "Same Idempotency-Key replayed; duplicate Kafka event",
            "One transfer, one debit, one payment; duplicate event ignored by the inbox."]],
          [3.0, 7.0, 7.0], font=8.4, first_col_bold=True)


# =========================================================================== 3 architecture
def chapter_architecture(doc):
    h1(doc, "3. Architecture")

    h2(doc, "3.1 Architectural drivers")
    para(doc,
         "The design is a reaction to four forces. First, money movement spans two services and an "
         "external clearing house, so a single ACID transaction is impossible; the system needs an "
         "explicit consistency model. Second, the clearing house is unreliable by nature, so failures "
         "must be expected, retried only when safe, and compensated when permanent. Third, the demo must "
         "be runnable and testable on one laptop without a container runtime. Fourth, the security and "
         "operational story must be realistic enough to review, not a mock.")
    table(doc,
          ["Driver", "Response"],
          [["No distributed transaction", "SAGA choreography over Kafka with compensating local "
                                          "transactions and terminal states."],
           ["At-least-once delivery", "Transactional outbox on the producer side, inbox dedupe on the "
                                      "consumer side, idempotent HTTP create."],
           ["External dependency can fail", "Feign + Resilience4j circuit breaker and retry; business "
                                             "rejections fail fast and are never retried."],
           ["Two services, two owners", "One schema per service; no cross-schema reads; Kafka events "
                                        "carry the contract; bank-common holds DTOs and enums."],
           ["Laptop-friendly build", "H2, WireMock and MockWebServer in tests; no Eureka or config "
                                     "server; env-var configuration."],
           ["Clear demo and review", "Deterministic clearing hooks, correlation ids, visible SAGA "
                                     "timeline, five generated diagrams."]],
          [5.2, 11.8], first_col_bold=True)

    h2(doc, "3.2 System context")
    para(doc,
         "Figure 1 shows the runtime picture. A browser talks to the Angular app, which calls the API "
         "gateway. The gateway validates the JWT and routes account and payment traffic. The two "
         "business services own separate MySQL schemas and collaborate on Kafka. Only payment-service "
         "speaks to the external clearing house, and only account-service issues tokens. The dotted "
         "line at the bottom is the compensation path.")
    figure(doc, "architecture.png", "Figure 1 — System context and runtime architecture", 16.2)

    h2(doc, "3.3 Module decomposition")
    table(doc,
          ["Module", "Type", "Port", "Owns", "Why it exists"],
          [["bank-common", "JAR library", "—", "DTOs, events, enums, error contract, topic names",
            "One contract for two services without sharing entities or persistence."],
           ["account-service", "Business service", "8081", "bank_accounts schema; customers, accounts, "
            "ledger, transfers, users, JWT issuing, SAGA initiator/compensator",
            "System of record for balances and the transfer aggregate."],
           ["payment-service", "Business service", "8082", "bank_payments schema; payments, clearing "
            "attempts, retries, statistics", "Isolates the unreliable external call and its retry policy."],
           ["api-gateway", "Edge service", "8080", "No data", "Single entry point, JWT validation, "
            "routing, correlation id, JSON auth errors."],
           ["external-clearing-simulator", "Test double", "8090", "In-memory decisions",
            "Stands in for a third-party bank with deterministic success, rejection and timeout hooks."],
           ["frontend", "SPA", "4200 / 80", "Browser state only",
            "Angular 19 UI for tellers and managers, relative /api calls through a proxy."]],
          [3.4, 2.5, 1.5, 5.5, 4.1], center_cols=(1, 2), font=8.2)

    h2(doc, "3.4 Collaboration styles")
    table(doc,
          ["Interaction", "Style", "Consistency", "Rationale"],
          [["SPA → gateway → service", "HTTP/JSON + Bearer JWT", "synchronous request",
            "Immediate feedback and a natural security boundary."],
           ["account-service → payment-service", "Feign (HTTP)", "read-only, degradable",
            "The transfer screen wants a live payment view; failure must not break the page."],
           ["payment-service → clearing house", "Feign (HTTP)", "external, at-most-once by key",
            "The third party exposes HTTP; a circuit breaker contains its failures."],
           ["account-service ↔ payment-service", "Kafka events", "eventual, at-least-once",
            "Decouples settlement, survives restarts and avoids a distributed transaction."]],
          [5.0, 3.6, 3.6, 4.8], font=8.4)

    h2(doc, "3.5 Runtime view: the happy path")
    para(doc, "The synchronous and asynchronous halves are deliberately separated:")
    steps = [
        ("1. Accept.", " The teller submits POST /api/transfers with an Idempotency-Key. The gateway "
                        "validates the JWT and forwards the request; the correlation id travels with it."),
        ("2. Debit locally.", " account-service locks the source row, validates status, currency, limit "
                              "and balance, debits the account, writes a TRANSFER_DEBIT ledger row, "
                              "creates the transfer as DEBITED and appends a FUNDS_DEBITED outbox row — "
                              "all in one transaction."),
        ("3. Return early.", " The API returns 201 with status DEBITED. The money is reserved; "
                             "settlement continues in the background."),
        ("4. Publish.", " The outbox publisher polls unpublished rows and sends FUNDS_DEBITED to "
                        "bank.saga.events, keyed by transferId."),
        ("5. Create payment.", " payment-service consumes the event, records it in its inbox and creates "
                               "one PENDING payment per transfer."),
        ("6. Clear.", " The payment processor claims the row (PENDING → PROCESSING) and calls the "
                      "clearing simulator outside a database transaction. A 200 ACCEPTED becomes SUCCESS "
                      "and appends PAYMENT_COMPLETED."),
        ("7. Complete.", " account-service consumes PAYMENT_COMPLETED, records it in the inbox, marks the "
                         "transfer COMPLETED and, for an internal target, credits it with a "
                         "TRANSFER_CREDIT ledger row."),
    ]
    for title, text in steps:
        lead(doc, title, text)

    h2(doc, "3.6 Runtime view: the compensation path")
    para(doc,
         "If the clearing house rejects the payment (HTTP 422) or all retry attempts are exhausted "
         "(503/504), payment-service records FAILED and appends PAYMENT_FAILED. account-service applies "
         "the compensation in a guarded transaction: DEBITED → COMPENSATING, credit the source account "
         "with a REVERSAL_CREDIT ledger row, then COMPENSATED. A late or duplicate failure event for a "
         "transfer that already completed is recorded in the inbox and ignored. Because the debit and "
         "the compensation are ordinary local transactions, the customer's balance is never left short.")
    callout(doc, "info", "Why the API never waits for clearing",
            "A synchronous end-to-end call would hold a database transaction open across a third-party "
            "network call and turn a clearing outage into an API outage. Returning DEBITED and settling "
            "asynchronously keeps the teller's workflow fast; the UI polls the transfer and payment view "
            "until a terminal state.")

    h2(doc, "3.7 Technology stack")
    table(doc,
          ["Layer", "Technology", "Version", "Use"],
          [["Language / runtime", "Java (Eclipse Temurin)", "21", "All backend modules"],
           ["Build", "Maven", "3.9.9", "Reactor build, Surefire/Failsafe, JaCoCo"],
           ["Framework", "Spring Boot", "3.3.5", "Web, validation, JPA, security, actuator"],
           ["Cloud", "Spring Cloud", "2023.0.3", "Gateway, OpenFeign, circuit breaker abstraction"],
           ["Resilience", "Resilience4j", "Spring Cloud starter", "Circuit breakers, retry, bulkhead"],
           ["Messaging", "Spring for Apache Kafka", "Boot-managed", "Producers, listeners, error handler, DLT"],
           ["Broker", "Apache Kafka (KRaft)", "3.9.1", "bank.saga.events + .dlt, 3 partitions"],
           ["Persistence", "Spring Data JPA / Hibernate", "Boot-managed", "Repositories, optimistic locking"],
           ["Database", "MySQL", "8.4 target", "bank_accounts and bank_payments schemas"],
           ["Migrations", "Flyway", "Boot-managed", "V1__init.sql per service"],
           ["Security", "Spring Security + JJWT", "JJWT 0.12.6", "HS256 issuing and resource servers"],
           ["API docs", "springdoc-openapi", "2.6.0", "Swagger UI and /v3/api-docs"],
           ["Frontend", "Angular (standalone)", "19.2", "SPA, signals, lazy routes, guards, interceptor"],
           ["Frontend language", "TypeScript", "5.7", "Strict templates and services"],
           ["Frontend tests", "Karma + Jasmine", "6.4 / 5.5", "Headless Chrome specs"],
           ["Backend tests", "JUnit 5, AssertJ, Mockito", "Boot-managed", "Unit and service tests"],
           ["Integration tests", "H2, WireMock, MockWebServer", "H2 2.x / WireMock 3.9.1", "No external servers"],
           ["Containers", "Docker, nginx", "Temurin 21 JRE / nginx 1.27", "Five images plus MySQL/Kafka"],
           ["Orchestration", "Kubernetes + kustomize", "1.29+", "Namespace, StatefulSets, Deployments, Ingress"]],
          [3.6, 5.2, 3.6, 4.6], font=8.2)

    h2(doc, "3.8 Key design decisions")
    table(doc,
          ["Decision", "Alternatives", "Why this one"],
          [["Choreography SAGA", "Orchestrator service, 2PC",
            "Two participants only; no extra single point of failure; events are already needed for "
            "decoupling. The state machine lives with the transfer aggregate."],
           ["Transactional outbox", "Kafka transactions, dual writes",
            "The domain change and the event row commit atomically in MySQL. Duplicates are possible and "
            "handled by the inbox; lost events are not."],
           ["Inbox table", "Idempotent SQL only",
            "A primary key on event_id gives a durable, auditable dedupe record and works for any "
            "consumer logic, not just simple updates."],
           ["Two schemas, shared server", "Database per service, shared schema",
            "Ownership is enforced by schema and credentials; a single MySQL instance keeps the laptop "
            "demo light. Nothing prevents splitting servers later."],
           ["JWT HS256, self-issued", "OIDC provider, RS256",
            "One fewer runtime dependency for the MVP; the secret is shared by configuration. The "
            "resource-server wiring is the same when an IdP is added."],
           ["Feign + Resilience4j", "RestClient + manual retry",
            "Declarative clients, standard circuit-breaker annotations and metrics; the fallback can "
            "distinguish rejection from unavailability."],
           ["H2 + WireMock tests", "Testcontainers",
            "Tests run anywhere with no Docker daemon. Kafka plumbing is covered by the end-to-end smoke "
            "test instead of embedded infrastructure."],
           ["UUIDs as CHAR(36)", "BINARY(16)",
            "Readable in SQL and logs; the Hibernate preferred UUID JDBC type is set to CHAR to avoid "
            "driver byte/string confusion. Storage cost is irrelevant at this scale."]],
          [4.2, 4.2, 8.6], font=8.2)

    h2(doc, "3.9 Known architectural limits")
    bullet(doc, "at-least-once delivery plus inbox means effects are exactly-once, but the topic can "
                "contain duplicates; monitoring must expect them.")
    bullet(doc, "the outbox publisher and Kafka listener share a JVM with the API; a noisy neighbour can "
                "affect latency. A dedicated worker would be the next step at scale.")
    bullet(doc, "one MySQL instance hosts both schemas in the demo. Schema ownership is logical, not "
                "physical.")
    bullet(doc, "the DLT has no automatic replay tool; an operator inspects and replays manually.")
    bullet(doc, "the target is credited after clearing, not at debit time; the UI shows DEBITED while "
                "settlement is in flight.")


# =========================================================================== 4 components
def chapter_components(doc):
    h1(doc, "4. Component design")

    h2(doc, "4.1 Layering convention")
    para(doc,
         "Both services follow the same shape: a thin web layer for HTTP and validation, a service layer "
         "that owns use cases and transaction boundaries, a domain layer with entities and invariants, a "
         "repository layer for persistence, and an integration layer for Feign/Kafka. Shared API types "
         "and the error contract live in bank-common. Dependencies point inward; controllers never touch "
         "repositories directly, and the domain never imports web or messaging classes.")
    code(doc,
         "web (controllers, DTO mapping, @PreAuthorize)\n"
         "  └─ service (use cases, @Transactional, outbox append)\n"
         "       ├─ domain (entities, state guards, money rules)\n"
         "       ├─ repository (Spring Data JPA)\n"
         "       └─ integration (Feign clients, Kafka listener, outbox publisher)")

    h2(doc, "4.2 account-service components")
    para(doc,
         "account-service is the system of record for money. It issues tokens, owns customers, accounts, "
         "the ledger and transfers, and is both the initiator and the compensator of the SAGA. Figure 2 "
         "shows the internal components of both services side by side.")
    figure(doc, "components.png", "Figure 2 — Component design of the two business services", 16.6)
    table(doc,
          ["Component", "Responsibility"],
          [["AuthController / JwtTokenService", "Validates BCrypt credentials, issues HS256 tokens with "
            "issuer bank-auth, subject, roles, fullName and customerId; exposes /api/auth/me."],
           ["CustomerController / CustomerService", "Search, create, update and activate/deactivate "
            "customers; uniqueness of email and national id."],
           ["AccountController / AccountService", "Open accounts, paged register, deposits, withdrawals, "
            "ledger reads and status changes. Money rules live in BankAccount."],
           ["TransferService", "Validates a transfer (active accounts, currency, per-transfer limit, "
            "balance, same-account rule), locks the source, debits, writes the ledger and outbox, and "
            "returns DEBITED. Idempotency-Key is checked first."],
           ["TransferSagaService", "Consumes terminal payment events: COMPLETED credits an internal "
            "target; FAILED moves DEBITED → COMPENSATING → COMPENSATED and reverses the debit."],
           ["AccountSagaListener", "@KafkaListener on bank.saga.events: reads headers, records event_id "
            "in the inbox, dispatches by type, and routes poison messages to the DLT."],
           ["OutboxPublisher", "Scheduled poll (2 s) of outbox_event; publishes JSON with eventType, "
            "eventId and correlationId headers, then marks published."],
           ["PaymentQueryService / PaymentQueryClient", "Feign call to payment-service for the live "
            "payment panel, guarded by the paymentQuery circuit breaker and a small bulkhead."],
           ["SecurityConfig / GlobalExceptionHandler", "Stateless JWT resource server, method security, "
            "CORS, JSON 401/403 and the shared ApiError envelope for every handled exception."],
           ["Repositories (7)", "Customer, account, transaction, transfer, user, outbox and processed "
            "event. findBy...ForUpdate uses SELECT ... FOR UPDATE on the hot account row."]],
          [5.2, 11.8], first_col_bold=True, font=8.4)

    h2(doc, "4.3 payment-service components")
    table(doc,
          ["Component", "Responsibility"],
          [["FundsDebitedListener", "@KafkaListener on bank.saga.events; inbox dedupe then delegates to "
            "PaymentCommandService. No business decision in the listener itself."],
           ["PaymentCommandService", "Creates exactly one payment per transfer (unique transfer_id), "
            "initial state PENDING, attempts 0."],
           ["PaymentProcessor", "Scheduled poll every 2 s: finds due PENDING rows, claims each one and "
            "delegates a single attempt; also recovers stuck PROCESSING rows after 5 minutes."],
           ["PaymentProcessingService", "Claims a payment, calls the clearing gateway outside any DB "
            "transaction, then records success, permanent failure or a scheduled retry."],
           ["ClearingGateway", "Feign client to the external house; maps responses and exceptions, and "
            "is the Resilience4j boundary (circuit breaker + retry)."],
           ["PaymentStateService", "Guarded transitions and the outbox writes: SUCCESS emits "
            "PAYMENT_COMPLETED; permanent failure emits PAYMENT_FAILED; transient failure increments "
            "attempts and sets nextAttemptAt."],
           ["PaymentQueryController / StatisticsService", "Journal reads, lookup by transfer and "
            "aggregate counts by status for the dashboard."],
           ["Repositories (3)", "Payment, outbox_event and processed_event against bank_payments."]],
          [5.2, 11.8], first_col_bold=True, font=8.4)
    para(doc,
         "The separation between PaymentProcessor and PaymentProcessingService is deliberate: the "
         "scheduler has no business rules, and one failed payment never aborts the batch. The clearing "
         "call sits between two short local transactions, so no row lock is held during network I/O.")

    h2(doc, "4.4 API gateway")
    para(doc,
         "The gateway is a reactive Spring Cloud Gateway application with no business logic. It is an "
         "OAuth2 resource server that validates the same HS256 token as the services, then routes by "
         "path: /api/auth/**, /api/customers/**, /api/accounts/** and /api/transfers/** to "
         "account-service; /api/payments/** to payment-service. Login and actuator health are public. "
         "A CorrelationIdWebFilter reuses or generates X-Correlation-Id, adds it to the downstream "
         "request and the response, and the services put it in the logging MDC. Authentication and "
         "authorisation failures are rendered as the shared ApiError JSON instead of an HTML error page.")

    h2(doc, "4.5 External clearing simulator")
    para(doc,
         "The simulator exists to make failure reproducible. It accepts POST /api/v1/clearing/payments "
         "with an Idempotency-Key and returns a clearing reference. Its behaviour is deterministic:")
    bullet(doc, "a target account ending in 0000 returns 422 BENEFICIARY_ACCOUNT_INVALID;")
    bullet(doc, "an amount with more than two decimals returns 422 AMOUNT_SCALE_INVALID;")
    bullet(doc, "a beneficiary name containing TIMEOUT sleeps and returns 504;")
    bullet(doc, "a configurable random draw can return 503 (CLEARING_FAILURE_RATE, default 0);")
    bullet(doc, "replaying the same Idempotency-Key returns the original decision, including rejections.")
    para(doc,
         "POST /chaos?failureRate=0.5 changes the random failure rate and POST /reset forgets decisions; "
         "GET /stats reports decisions and the current rate. It is intentionally not JWT-protected "
         "because it represents a third party outside the bank's trust boundary.")

    h2(doc, "4.6 Angular front end")
    para(doc,
         "The SPA is Angular 19 with standalone components, signals, lazy-loaded routes and a single "
         "design system in styles.css. The functional authGuard protects the shell; an HTTP interceptor "
         "attaches the bearer token and normalises errors. All API URLs are relative, so the dev proxy "
         "and nginx can route /api without CORS in the browser.")
    table(doc,
          ["Route", "Page and purpose"],
          [["/login", "Sign-in form; stores token and profile; shows seeded demo credentials."],
           ["/dashboard", "Portfolio summary, recent transfers and payment statistics."],
           ["/customers", "Search, create and edit customers; open an account from a customer."],
           ["/accounts", "Account register, balances, status changes, ledger and cash movements."],
           ["/transfers", "Transfer form with idempotency key; SAGA timeline, status polling, "
            "compensation explanation and live payment panel."],
           ["/payments", "Payment journal with status filters, attempts, clearing reference and stats."]],
          [3.2, 13.8], first_col_bold=True, font=8.4)

    h2(doc, "4.7 Cross-cutting behaviour")
    bullet(doc, "request records use jakarta.validation annotations; errors become 400 "
                "VALIDATION_FAILED with a fieldErrors array, and the same envelope is used for 401, 403, "
                "404, 409, 422, 500 and 503.", "Validation and errors:")
    bullet(doc, "the gateway or the caller supplies X-Correlation-Id; it is echoed, stored in the MDC "
                "and included in every ApiError, so one id connects gateway, service, listener and "
                "outbox logs.", "Correlation:")
    bullet(doc, "each service exposes /actuator/health with readiness and liveness groups, metrics, "
                "Prometheus and circuit-breaker endpoints. Health details require a manager/admin token.",
           "Observability:")
    bullet(doc, "springdoc publishes /v3/api-docs and Swagger UI per service. The gateway is the public "
                "entry point; service UIs are useful during development.", "API documentation:")
    bullet(doc, "Optimistic locking (@Version) protects aggregate state; pessimistic row locks protect "
                "balances; unique indexes protect idempotency keys, transfer ids and inbox event ids.",
           "Concurrency:")


# =========================================================================== 5 data
def chapter_data(doc):
    h1(doc, "5. Data design")

    h2(doc, "5.1 Ownership and conventions")
    para(doc,
         "Each business service owns one MySQL schema and never reads the other's tables. Cross-service "
         "state travels as Kafka events; the receiving service stores what it needs in its own schema. "
         "There are no foreign keys across schemas and no shared entities. bank-common contains only "
         "API/event contracts and enums, never JPA mappings.")
    table(doc,
          ["Schema", "Owner", "Tables"],
          [["bank_accounts", "account-service", "customer, bank_account, account_transaction, transfer, "
                                                "app_user, outbox_event, processed_event"],
           ["bank_payments", "payment-service", "payment, outbox_event, processed_event"]],
          [3.6, 3.6, 9.8], font=8.6, first_col_bold=True)
    para(doc, "Schema-wide conventions:")
    bullet(doc, "UUID primary keys stored as CHAR(36), generated in Java; all UUID columns, including "
                "foreign keys, use the same type.")
    bullet(doc, "money is DECIMAL(19,2) mapped to BigDecimal, never floating point; rounding is "
                "HALF_EVEN and validation limits amounts to two decimals.")
    bullet(doc, "timestamps are DATETIME(6) in UTC (hibernate.jdbc.time_zone=UTC and serverTimezone=UTC).")
    bullet(doc, "every mutable entity has version for optimistic locking plus created_at/updated_at.")
    bullet(doc, "enums are stored as readable VARCHAR strings; charset is utf8mb4 everywhere.")
    bullet(doc, "Flyway owns the schema (ddl-auto: none); infra/mysql/init only creates databases and "
                "the application user.")

    h2(doc, "5.2 Table inventory")
    table(doc,
          ["Table", "Purpose", "Keys and indexes worth knowing"],
          [["customer", "Customer master data and status", "uk_customer_number, uk_customer_email, "
                                                           "ix_customer_last_name"],
           ["bank_account", "Authoritative balance, limit, status", "uk_account_number, "
                                                                   "ix_account_customer; FK to customer"],
           ["account_transaction", "Append-only ledger with signed amount and balance_after",
            "ix_txn_account(account_number, created_at), ix_txn_transfer"],
           ["transfer", "SAGA aggregate and its timeline", "uk_transfer_reference, "
                                                            "uk_transfer_idempotency, ix_transfer_status"],
           ["app_user", "Staff login and role", "uk_user_username; BCrypt hash only"],
           ["payment", "Clearing participant state", "uk_payment_transfer, ix_payment_due(status, "
                                                     "next_attempt_at)"],
           ["outbox_event", "Transactional outbox", "ix_outbox_pending(published_at, created_at)"],
           ["processed_event", "Inbox / dedupe record", "PK event_id, consumer, processed_at"]],
          [3.2, 6.2, 7.6], font=8.3, first_col_bold=True)

    h2(doc, "5.3 Outbox and inbox in detail")
    para(doc,
         "The outbox and inbox are the two halves of the reliability contract. The outbox row is written "
         "in the same local transaction as the domain change, so a committed transfer always has a "
         "pending event. A scheduled publisher sends the oldest unpublished rows and only then sets "
         "published_at. If the process dies between the send and the update, the event is sent again — "
         "the inbox makes the duplicate harmless.")
    code(doc,
         "-- producer side (both services)\n"
         "INSERT INTO outbox_event (id, aggregate_id, event_type, payload, attempts, created_at)\n"
         "VALUES (?, ?, 'FUNDS_DEBITED', '{...}', 0, UTC_TIMESTAMP(6));\n"
         "-- committed together with the debit and transfer rows\n"
         "\n"
         "-- consumer side (both services)\n"
         "INSERT INTO processed_event (event_id, consumer, processed_at) VALUES (?, 'account-service', ?);\n"
         "-- duplicate key => already applied => skip; business change commits in the same TX")
    para(doc,
         "Kafka headers carry eventType, eventId and correlationId. The listener reads eventType first "
         "and deserialises into the concrete record, so the payload can stay a plain JSON string. "
         "Unknown types are ignored, which allows additive evolution without breaking old consumers.")

    h2(doc, "5.4 UUID storage: a bug worth recording")
    callout(doc, "warn", "CHAR(36), not BINARY(16)",
            "Hibernate 6 binds UUIDs as BINARY(16) on MySQL by default while the Flyway schema uses "
            "CHAR(36). The first local run failed with “Incorrect string value: '\\xAC\\xED…' for column "
            "'id'”. The fix is hibernate.type.preferred_uuid_jdbc_type: CHAR in both services. If you "
            "change the schema to BINARY(16), remove that setting and migrate every UUID column, "
            "including foreign keys.")
    para(doc,
         "The same class of problem appears in logs and SQL clients if a column is CHAR and the driver "
         "binds bytes. The setting is part of the committed configuration and is covered by the "
         "integration tests, which run the same mappings on H2.")

    h2(doc, "5.5 Transactions and concurrency")
    para(doc,
         "Every use case is one local transaction. The transfer initiation is the clearest example: lock "
         "the source account, validate, debit, write the ledger row, insert the transfer and append the "
         "outbox event — all or nothing. If the balance check fails, no transfer and no event exist.")
    code(doc,
         "@Transactional\n"
         "public TransferResponse initiate(CreateTransferRequest request, String key) {\n"
         "    // idempotency lookup first\n"
         "    BankAccount source = accountRepository.findByAccountNumberForUpdate(number).orElseThrow();\n"
         "    source.ensureActive(); source.ensureCurrency(currency); source.ensureWithinTransferLimit(amount);\n"
         "    Transfer transfer = transferRepository.save(new Transfer(...));\n"
         "    source.debit(amount);\n"
         "    transactionRepository.save(new AccountTransaction(..., TRANSFER_DEBIT, ...));\n"
         "    transfer.markDebited();\n"
         "    outboxService.append(transfer.getId(), new FundsDebitedEvent(...));\n"
         "    return TransferResponse.from(transfer);\n"
         "}")
    bullet(doc, "pessimistic row locks (SELECT ... FOR UPDATE) serialise debits on the same account; "
                "the per-transfer limit is checked inside the same transaction.")
    bullet(doc, "optimistic locking (@Version) protects transfer and payment state changes; a concurrent "
                "consumer that loses the race retries or is ignored by the status guard.")
    bullet(doc, "the clearing HTTP call is made with no database transaction open, so a slow third party "
                "does not hold row locks.")
    bullet(doc, "the inbox insert and the business change commit together; a unique violation means the "
                "event was already applied.")

    h2(doc, "5.6 Migrations and reset")
    para(doc,
         "Flyway applies V1__init.sql at startup with baseline-on-migrate. Never edit an applied "
         "migration: add V2__description.sql and keep changes backward compatible for one release. To "
         "reset a local environment, drop both databases, re-run infra/mysql/init/01-databases.sql and "
         "restart the services; Flyway recreates the schema and the seeder repopulates demo data.")
    code(doc,
         "DROP DATABASE bank_accounts;\n"
         "DROP DATABASE bank_payments;\n"
         "-- re-run infra/mysql/init/01-databases.sql, then restart account/payment services")

    h2(doc, "5.7 Test database")
    para(doc,
         "Integration tests use H2 in MySQL mode (MODE=MySQL;DATABASE_TO_LOWER=TRUE) with Flyway disabled "
         "and ddl-auto: create-drop. Queries deliberately avoid MySQL-only syntax so the same mappings "
         "work on H2. This is why the tests need no database server, but it also means the H2 schema is "
         "generated from entities rather than from Flyway — the production schema is verified by the "
         "local MySQL run instead.")


# =========================================================================== 6 saga
def chapter_saga(doc):
    h1(doc, "6. SAGA and messaging")

    h2(doc, "6.1 Why a SAGA")
    para(doc,
         "A transfer touches two services and a third-party clearing house. A single ACID transaction "
         "across them is not possible: the clearing house is outside the trust boundary and each service "
         "owns a separate schema. The system therefore uses the SAGA pattern in choreography form. Each "
         "step is a local transaction; a later failure triggers explicit compensations for the steps "
         "already committed.")
    table(doc,
          ["Concept", "In this project"],
          [["Local transaction", "One service, one schema, atomic — debit + ledger + transfer + outbox, "
                                 "or payment outcome + outbox + inbox."],
           ["SAGA step", "A Kafka event connecting two local transactions (FUNDS_DEBITED, "
                         "PAYMENT_COMPLETED, PAYMENT_FAILED)."],
           ["Compensation", "Credit the source account back and move the transfer to COMPENSATED; never "
                            "delete history."],
           ["Delivery guarantee", "At-least-once from Kafka, deduplicated by the inbox; effects are "
                                  "effectively-once."],
           ["Ordering", "All events of one transfer use transferId as the Kafka key, so they land on one "
                        "partition and stay ordered."]],
          [4.0, 13.0], first_col_bold=True, font=8.5)

    h2(doc, "6.2 Participants and messages")
    table(doc,
          ["Step", "Actor", "Local transaction", "Emits"],
          [["1", "account-service", "Debit source, ledger row, transfer = DEBITED, outbox row",
            "FUNDS_DEBITED"],
           ["2", "payment-service", "Inbox insert, payment = PENDING", "—"],
           ["3", "payment-service", "PROCESSING → clearing → SUCCESS or FAILED, inbox/outbox",
            "PAYMENT_COMPLETED / PAYMENT_FAILED"],
           ["4a", "account-service", "Inbox insert, credit internal target, transfer = COMPLETED, outbox",
            "TRANSFER_COMPLETED"],
           ["4b", "account-service", "Inbox insert, COMPENSATING, credit source, REVERSAL_CREDIT, "
                                     "COMPENSATED, outbox", "TRANSFER_COMPENSATED"]],
          [1.2, 3.2, 9.2, 3.4], center_cols=(0,), font=8.4)
    para(doc,
         "The topic is bank.saga.events with three partitions; the dead-letter topic is "
         "bank.saga.events.dlt. Every message is JSON with the headers eventType, eventId and "
         "correlationId. TRANSFER_COMPLETED and TRANSFER_COMPENSATED are published for audit and "
         "notifications; the MVP flow does not consume them. The concrete event records "
         "(FundsDebitedEvent, PaymentCompletedEvent, PaymentFailedEvent, TransferStatusChangedEvent) "
         "implement the sealed SagaEvent interface in bank-common.")

    h2(doc, "6.3 Sequence: success and compensation")
    para(doc,
         "Figure 3 is the end-to-end sequence. The top half is the happy path: synchronous debit, "
         "asynchronous clearing, asynchronous completion. The lower half is the compensation triggered "
         "by a business rejection or exhausted retries. Note that the API response (201 DEBITED) happens "
         "before any clearing call, and that every arrow crossing Kafka is mediated by an outbox row on "
         "the producer side and an inbox row on the consumer side.")
    figure(doc, "saga-sequence.png", "Figure 3 — SAGA sequence: success and compensation paths", 16.6)

    h2(doc, "6.4 Transfer state machine")
    para(doc,
         "The transfer aggregate is the SAGA's source of truth. Transitions are methods on the entity "
         "(markDebited, markCompleted, markCompensating, markCompensated, markFailed) that call "
         "requireStatus with the expected source state. A transition from an unexpected state throws, "
         "and the listener treats that as “already handled” only after checking the inbox and the "
         "current status. INITIATED is transient: the API only returns after the debit, so clients "
         "normally see DEBITED or a terminal state.")
    figure(doc, "transfer-states.png", "Figure 4 — Transfer state machine", 15.6)
    table(doc,
          ["State", "Meaning", "Next states"],
          [["INITIATED", "Persisted inside the debit transaction; not normally observable", "DEBITED, FAILED"],
           ["DEBITED", "Source debited, FUNDS_DEBITED committed; settlement in flight",
            "COMPLETED, COMPENSATING"],
           ["COMPLETED", "Terminal: clearing accepted, internal target credited", "—"],
           ["COMPENSATING", "Failure received; compensation transaction in progress", "COMPENSATED"],
           ["COMPENSATED", "Terminal: source credited back, ledger reversal written", "—"],
           ["FAILED", "Terminal: transfer could not be started/debited at all", "—"]],
          [3.2, 9.0, 4.8], first_col_bold=True, font=8.5)

    h2(doc, "6.5 Payment state machine")
    para(doc,
         "Payment has its own, simpler machine. PENDING is both “queued” and “waiting for a retry”; "
         "PROCESSING means an attempt is running. SUCCESS and FAILED are terminal. A transient failure "
         "returns the payment to PENDING, increments attempts and sets nextAttemptAt with exponential "
         "backoff from 2 seconds (2 s, 4 s, 8 s). A PROCESSING row older than five minutes is recovered "
         "and retried so a crash mid-call cannot strand money.")
    code(doc,
         "create ──▶ PENDING ──claim──▶ PROCESSING ──clearing ok──▶ SUCCESS\n"
         "             ▲                    │\n"
         "             │                    ├─ business rejection (4xx) ──▶ FAILED\n"
         "             └── retry scheduled ─┴─ transient failure ─────────┘ (attempts < max)\n"
         "                                  └─ attempts exhausted ──────▶ FAILED")

    h2(doc, "6.6 Idempotency at three levels")
    table(doc,
          ["Level", "Mechanism", "What it prevents"],
          [["HTTP", "Idempotency-Key stored in transfer.idempotency_key with a unique index; a repeat "
                    "returns the original transfer.",
            "Double debit from a client retry."],
           ["Producer", "Transactional outbox: domain change and event row commit together; the publisher "
                        "may send twice but never loses an event.",
            "Lost events and phantom events."],
           ["Consumer", "Inbox: processed_event.event_id is the primary key and is inserted in the same "
                        "transaction as the business change.",
            "Double credit/debit from redelivery."],
           ["Clearing", "Idempotency-Key = payment id sent to the external house; the simulator replays "
                        "the original decision.",
            "Double settlement after a timeout."]],
          [2.4, 9.6, 5.0], first_col_bold=True, font=8.4)
    callout(doc, "note", "Header optional, key not",
            "POST /api/transfers still works without an Idempotency-Key, but a retry can duplicate the "
            "transfer. The Angular client always sends a UUID. A stricter extension would compare the "
            "payload for a reused key and return 409 IDEMPOTENCY_CONFLICT; the error code already exists.")

    h2(doc, "6.7 Retries and dead letters")
    table(doc,
          ["Layer", "Policy"],
          [["HTTP create", "No automatic retry; the client resends with the same idempotency key."],
           ["Outbox publisher", "Every 2 s, oldest first; retries until published and records "
                                "attempts/last_error."],
           ["Kafka listener", "Spring DefaultErrorHandler with fixed backoff, then publish to "
                              "bank.saga.events.dlt."],
           ["Clearing call", "Resilience4j Retry, 2 attempts, 300 ms apart, only for "
                             "ClearingUnavailableException."],
           ["Payment document", "Up to PAYMENT_MAX_ATTEMPTS (3) with exponential backoff from 2 s."],
           ["Stuck PROCESSING", "Recovered after 5 minutes and retried."],
           ["Business rejection", "Never retried, never counted as a circuit-breaker failure."]],
          [4.4, 12.6], first_col_bold=True, font=8.5)

    h2(doc, "6.8 Failure matrix")
    table(doc,
          ["Failure point", "Effect", "Recovery"],
          [["Debit fails (balance, status, limit)", "No transfer, 4xx", "Caller fixes input"],
           ["API crashes after commit", "Transfer exists and proceeds", "Client retries with the same "
                                                                        "idempotency key"],
           ["Kafka down", "Transfer stays DEBITED, outbox grows", "Publisher retries; reconnect"],
           ["Duplicate FUNDS_DEBITED", "Second copy has no effect", "Inbox primary key"],
           ["Payment service down at debit", "Event waits on the topic", "Consumed on restart"],
           ["Clearing 503/timeout", "Retried up to 3 attempts", "Then PAYMENT_FAILED → compensation"],
           ["Clearing 422", "Immediate permanent failure", "Compensation"],
           ["Account service down during compensation", "Offset not committed; event stays",
            "Redelivered on restart"],
           ["Source frozen before compensation", "Credit still succeeds (credits ignore status)",
            "Transfer COMPENSATED"],
           ["Duplicate/late PAYMENT_COMPLETED after failure", "Ignored by status guard", "Inbox + guard"],
           ["Poison message", "Retries then DLT", "Inspect and replay manually"]],
          [5.2, 6.0, 5.8], font=8.2)

    h2(doc, "6.9 Operational visibility")
    bullet(doc, "the transfer and payment APIs expose the whole timeline; the UI renders it as a "
                "stepper with timestamps and failure reason.")
    bullet(doc, "every log line carries [correlationId] in the MDC, sourced from the gateway header or "
                "the Kafka header.")
    bullet(doc, "outbox_event.attempts and last_error reveal a stuck publisher; processed_event is an "
                "audit of which events each service applied.")
    bullet(doc, "actuator exposes circuit-breaker state and metrics; /actuator/prometheus includes "
                "Resilience4j and Kafka client metrics.")
    bullet(doc, "the DLT can be inspected with kafka-console-consumer; replay is deliberate and manual "
                "in the MVP.")


# =========================================================================== 7 security
def chapter_security(doc):
    h1(doc, "7. Security")

    h2(doc, "7.1 Authentication model")
    para(doc,
         "The SPA authenticates against account-service (POST /api/auth/login) and receives a short-lived "
         "HS256 JWT. Every other call goes through the gateway, which validates the token before "
         "proxying. account-service and payment-service validate the same token again as OAuth2 resource "
         "servers, so a misconfigured route or a direct port call cannot skip authorisation. There is no "
         "server-side session: the token is the session, which keeps the services stateless.")
    code(doc,
         "SPA ──login──▶ account-service ──issues HS256 JWT──▶ SPA stores token\n"
         "SPA ──Authorization: Bearer ...──▶ gateway ──validates──▶ service ──validates again──▶ controller")

    h2(doc, "7.2 Token contents")
    table(doc,
          ["Claim", "Example", "Used for"],
          [["sub", "teller1", "Username and /api/auth/me"],
           ["iss", "bank-auth", "Validated by every decoder"],
           ["aud", "bank-frontoffice", "Audience (informational in the MVP)"],
           ["jti", "UUID", "Unique token id; supports future revocation lists"],
           ["iat / exp", "now / now + 3600 s", "One-hour lifetime"],
           ["uid", "user UUID", "Stable identity independent of username"],
           ["name", "Priya Sharma", "Display name"],
           ["roles", "[\"TELLER\"]", "Mapped to ROLE_TELLER authorities"],
           ["customerId", "UUID or absent", "Reserved for a future customer portal"]],
          [2.8, 5.2, 9.0], font=8.5, first_col_bold=True)
    para(doc,
         "The secret comes from JWT_SECRET (bank.security.jwt.secret). The application refuses to start "
         "with a secret shorter than 32 bytes because HS256 needs a 256-bit key. The development default "
         "is committed for convenience and must be overridden anywhere shared. All four JVMs must use "
         "the same secret and issuer; rotating means deploying a new secret and invalidating existing "
         "tokens, which is also a blunt form of revocation.")

    h2(doc, "7.3 Passwords and errors")
    bullet(doc, "passwords are BCrypt hashes (strength 10) in app_user.password_hash; the plaintext "
                "never touches the database or logs.")
    bullet(doc, "login uses PasswordEncoder.matches and returns the same 401 INVALID_CREDENTIALS whether "
                "the user exists or not, preventing username enumeration.")
    bullet(doc, "there is no password change, lockout or MFA in the MVP — documented as a production gap.")
    bullet(doc, "401/403 responses are JSON ApiError documents written by SecurityErrorWriter (MVC) and "
                "ReactiveSecurityErrorWriter (gateway), so the SPA has one error component.")
    para(doc, "Seeded development accounts:")
    table(doc,
          ["Username", "Password", "Role", "Person"],
          [["teller1", "Teller@123", "TELLER", "Priya Sharma"],
           ["manager1", "Manager@123", "MANAGER", "Rahul Verma"],
           ["admin", "Admin@123", "ADMIN", "Administrator"]],
          [4.0, 4.4, 3.6, 5.0], font=8.8, center_cols=(1, 2))

    h2(doc, "7.4 Authorisation matrix")
    table(doc,
          ["Endpoint group", "TELLER", "MANAGER", "ADMIN"],
          [["POST /api/auth/login; GET /api/auth/me", "Yes", "Yes", "Yes"],
           ["GET customers, accounts, ledger, transfers, payments", "Yes", "Yes", "Yes"],
           ["POST/PUT customer; open account; deposit/withdraw; create transfer", "Yes", "Yes", "Yes"],
           ["PATCH customer status", "—", "Yes", "Yes"],
           ["PATCH account status (ACTIVE/FROZEN/CLOSED)", "—", "Yes", "Yes"],
           ["GET /actuator/health details, circuit breakers", "—", "Yes", "Yes"],
           ["POST /api/v1/clearing/** (simulator)", "No JWT — third party", "", ""]],
          [10.4, 2.2, 2.2, 2.2], center_cols=(1, 2, 3), font=8.5)
    para(doc,
         "Reads are open to every authenticated role because a teller needs the same ledger view as a "
         "manager. Administrative state changes require MANAGER or ADMIN. The SPA hides menu items the "
         "role cannot use, but that is cosmetic: the server is the only authority. A role is attached "
         "to the token at login, so revoking it in the database does not affect an issued token until it "
         "expires or the user signs in again.")

    h2(doc, "7.5 Gateway and defence in depth")
    para(doc,
         "The gateway is a reactive Spring Cloud Gateway with @EnableWebFluxSecurity. "
         "oauth2ResourceServer().jwt() validates signature, exp, nbf and iss; a "
         "JwtGrantedAuthoritiesConverter reads the roles claim and prefixes ROLE_. Login and actuator "
         "health are public; everything else requires a token. Authorised requests are proxied "
         "unchanged, preserving Authorization and X-Correlation-Id (generated when absent).")
    callout(doc, "info", "Two layers, one token",
            "The gateway is an optimisation and a single public entry point, not the only line of "
            "defence. Calling http://localhost:8081 directly without a token is still rejected by the "
            "service's own resource-server filter chain.")

    h2(doc, "7.6 CORS and browser behaviour")
    para(doc,
         "CORS is configured identically in the gateway and account-service "
         "(bank.cors.allowed-origins / CORS_ALLOWED_ORIGINS). Defaults allow http://localhost:4200, "
         "http://localhost:8080 and http://localhost. Allowed headers include Authorization, "
         "Content-Type, X-Correlation-Id and Idempotency-Key; exposed headers are X-Correlation-Id and "
         "Location. In the containerised topology nginx serves the SPA and proxies /api from the same "
         "origin, so CORS is not involved at all.")

    h2(doc, "7.7 Known security limits")
    bullet(doc, "the JWT secret, database passwords and Kubernetes secret are demo values in the "
                "repository; replace them before any shared deployment.")
    bullet(doc, "HS256 with a shared secret is simpler than an IdP with RS256, but every service can "
                "mint tokens. Moving to OIDC changes configuration, not the resource-server code.")
    bullet(doc, "there is no refresh token, revocation list, lockout, MFA or password policy.")
    bullet(doc, "Kafka is PLAINTEXT and MySQL is exposed on the host in the demo topology; do not "
                "publish these ports on an untrusted network.")
    bullet(doc, "the clearing simulator is intentionally unauthenticated because it stands outside the "
                "bank boundary.")


# =========================================================================== 8 resilience
def chapter_resilience(doc):
    h1(doc, "8. Resilience")

    h2(doc, "8.1 Failure modes")
    para(doc,
         "Resilience here is about containing two very different failures. The clearing house can be "
         "slow, return 5xx or time out — transient problems where a bounded retry is appropriate. It can "
         "also reject a payment deterministically (invalid beneficiary, bad amount) — a business outcome "
         "where retrying is wrong. Conflating the two was an actual bug during development: a generic "
         "Resilience4j fallback turned a rejection into a retry. The final design has separate exception "
         "types (ClearingRejectedException vs ClearingUnavailableException), a fallback that rethrows "
         "rejections, and a retry configuration that only matches the transient type.")

    h2(doc, "8.2 Circuit breakers")
    table(doc,
          ["Setting", "clearingService (payment)", "paymentQuery (account)"],
          [["Sliding window", "COUNT_BASED, 10 calls", "COUNT_BASED, 10 calls"],
           ["Minimum calls", "5", "5"],
           ["Failure rate threshold", "50%", "50%"],
           ["Open state duration", "15 s", "10 s"],
           ["Half-open permitted calls", "2", "2"],
           ["Automatic OPEN → HALF_OPEN", "Yes", "Yes"],
           ["Ignored exceptions", "ClearingRejectedException", "—"],
           ["Bulkhead", "—", "Thread-pool bulkhead: 2–4 threads, queue 16"],
           ["Health indicator", "Yes", "Yes"]],
          [5.4, 6.0, 5.6], font=8.6)
    para(doc,
         "The clearing breaker protects payment-service from hammering a sick third party. When it "
         "opens, calls fail fast with ClearingUnavailableException, the payment returns to PENDING (or "
         "eventually FAILED when attempts are exhausted) and the saga compensates. The paymentQuery "
         "breaker protects the transfer screen: if payment-service is down, the panel degrades to "
         "available: false while the transfer itself remains readable.")

    h2(doc, "8.3 Retry semantics")
    para(doc,
         "There are three independent retry layers, each with a different scope and safety argument:")
    table(doc,
          ["Layer", "Configuration", "Why it is safe"],
          [["Resilience4j Retry", "2 attempts, 300 ms, ClearingUnavailableException only",
            "The clearing call is idempotent by payment id; a timeout may have settled, so a replay "
            "returns the original decision at the simulator."],
           ["Payment attempts", "PAYMENT_MAX_ATTEMPTS=3, exponential 2 s → 4 s → 8 s",
            "Each attempt is a new claim of the same payment row; attempts and nextAttemptAt make the "
            "schedule durable across restarts."],
           ["Outbox publisher", "Every 2 s until published",
            "Rows are only marked after a successful send; duplicates are absorbed by the inbox."]],
          [3.8, 6.4, 6.8], font=8.3, first_col_bold=True)
    para(doc,
         "Business rejections are never retried and are excluded from the circuit-breaker failure rate. "
         "Malformed Kafka payloads are not retried either: they are wrapped and sent straight to the "
         "DLT, because redelivery cannot fix them.")

    h2(doc, "8.4 Graceful degradation")
    para(doc,
         "GET /api/transfers/{id}/payment calls payment-service through Feign. If the service is down or "
         "the breaker is open, account-service returns HTTP 200 with available: false, payment: null and "
         "a human-readable message. The transfer page still renders the SAGA timeline from local data. "
         "This is a deliberate product decision: a monitoring panel must not take down a working "
         "transfer screen. The fallback never masks a mutation — no write path degrades silently.")

    h2(doc, "8.5 Observability")
    bullet(doc, "actuator health includes readiness/liveness groups; health details require "
                "MANAGER/ADMIN.")
    bullet(doc, "/actuator/circuitbreakers and /actuator/circuitbreakerevents expose breaker state and "
                "transitions; Prometheus carries Resilience4j and Kafka client metrics.")
    bullet(doc, "structured logs include correlation id, transfer id, event id and attempt number where "
                "relevant.")
    bullet(doc, "the payment entity stores attempts, nextAttemptAt, failureReason and the clearing "
                "reference, so the UI and an operator can reconstruct what happened.")
    bullet(doc, "outbox_event.attempts, last_error and published_at expose a stalled publisher without "
                "extra tooling.")

    h2(doc, "8.6 Limits")
    para(doc,
         "The breakers are per-instance (in-memory), not cluster-wide. With multiple replicas each JVM "
         "learns independently; a shared metrics backend or service mesh would be needed for global "
         "state. Retry counts and timeouts are tuned for a demo; they are configuration, not constants. "
         "There is no bulkhead around the clearing call itself, only around the payment query.")


# =========================================================================== 9 implementation
def chapter_implementation(doc):
    h1(doc, "9. Implementation")

    h2(doc, "9.1 Repository layout")
    code(doc,
         "springMsKafkaDocker/\n"
         "├─ pom.xml                     reactor: bank-common, two services, gateway, simulator\n"
         "├─ bank-common/                shared API records, events, enums, ErrorCode, KafkaTopics\n"
         "├─ account-service/            customers, accounts, ledger, transfers, auth, SAGA compensator\n"
         "├─ payment-service/            payments, clearing client, retries, statistics, SAGA participant\n"
         "├─ api-gateway/                reactive gateway, JWT resource server, routing, correlation id\n"
         "├─ external-clearing-simulator/ fake bank with deterministic hooks and chaos endpoints\n"
         "├─ frontend/                   Angular 19 SPA, Karma specs, nginx config, Dockerfile\n"
         "├─ infra/mysql/init/          creates bank_accounts, bank_payments, bankuser\n"
         "├─ docker/Dockerfile.service  parameterised multi-stage build for the four JVMs\n"
         "├─ k8s/                        namespace, config/secret, mysql, kafka, apps, frontend, ingress\n"
         "├─ scripts/                    build, run-local, smoke-test, package, this doc generator\n"
         "├─ docs/                       chapters 01–12, diagrams/, Readme.docx\n"
         "├─ docker-compose.yml          full local topology with health checks\n"
         "└─ .env.example                ports, credentials, demo switches")

    h2(doc, "9.2 Build order")
    para(doc,
         "The reactor is ordered by dependency: bank-common first, then account-service, payment-service, "
         "api-gateway and external-clearing-simulator. Both business services and the gateway depend on "
         "bank-common; the gateway does not depend on the services at compile time because it routes by "
         "URL. The root POM pins Spring Boot 3.3.5, Spring Cloud 2023.0.3, Java 21, JJWT 0.12.6, "
         "springdoc 2.6.0, WireMock 3.9.1 and JaCoCo 0.8.12, and wires Surefire for *Test and Failsafe "
         "for *IT.")
    code(doc,
         "mvn -B clean verify            # reactor, unit + integration tests, coverage\n"
         "mvn -B clean package -DskipTests\n"
         "mvn -B -pl account-service -am spring-boot:run")

    h2(doc, "9.3 Implementation highlights")
    table(doc,
          ["Area", "Where", "What to look at"],
          [["Shared contract", "bank-common", "ApiError, PageResponse, ErrorCode, SagaEvent and the four "
                                              "event records, KafkaTopics/SecurityClaims constants."],
           ["Error handling", "each service web/error", "@RestControllerAdvice maps typed exceptions to "
                                                        "ApiError; MethodArgumentNotValidException adds "
                                                        "fieldErrors; a fallback returns INTERNAL_ERROR "
                                                        "without leaking stack traces."],
           ["Security", "SecurityConfig + JwtTokenService", "Stateless filter chain, JwtDecoder with issuer "
                                                            "validation, role converter, @PreAuthorize, "
                                                            "JSON entry point/denied handler."],
           ["Outbox", "OutboxService + OutboxPublisher", "append() inside the business transaction; "
                                                         "scheduled publisher sends headers and marks "
                                                         "published, tracking attempts and last_error."],
           ["Inbox", "SagaEvent listeners", "existsById check plus insert in the same transaction; the "
                                            "listener dispatches by header and sends poison messages to "
                                            "the DLT."],
           ["Transfer aggregate", "Transfer entity", "Reference generation (TRF + 8 digits + 2 letters), "
                                                     "status guards, optimistic version, terminal "
                                                     "timestamps."],
           ["Money rules", "BankAccount entity", "BigDecimal scale 2/HALF_EVEN, debit/credit, limit, "
                                                 "status; credits deliberately ignore account status so "
                                                 "compensation cannot be blocked."],
           ["Clearing client", "ClearingGateway + error decoder", "Maps 2xx to ACCEPTED, 4xx to "
                                                                  "ClearingRejectedException, 5xx/timeout "
                                                                  "to ClearingUnavailableException; "
                                                                  "fallback rethrows rejections."],
           ["Payment processor", "PaymentProcessor + PaymentStateService", "Due query, claim, attempt, "
                                                                           "retry schedule, stuck "
                                                                           "recovery, outbox writes."],
           ["Frontend core", "frontend/src/app/core", "AuthService (signals + sessionStorage), "
                                                     "authInterceptor, authGuard, ApiService, "
                                                     "NotificationService, format helpers."],
           ["Frontend pages", "frontend/src/app/pages", "Shell/nav, login, dashboard, customers, accounts, "
                                                       "transfers with polling and payment panel, "
                                                       "payments journal."]],
          [3.0, 4.4, 9.6], font=8.0, first_col_bold=True)

    h2(doc, "9.4 Front-end implementation")
    para(doc,
         "The Angular app is standalone and lazy-loaded. AuthService keeps the token and profile in "
         "memory and sessionStorage; the functional authGuard redirects unauthenticated users to /login; "
         "authInterceptor adds Authorization and X-Correlation-Id, and on 401 clears the session and "
         "returns to login. ApiService centralises typed HTTP calls and error extraction, so pages do "
         "not repeat URL or error handling.")
    para(doc,
         "The transfers page is the richest screen. It creates an idempotency key per submission, shows "
         "the SAGA state as a timeline, polls GET /api/transfers/{id} while the state is non-terminal, "
         "and renders the live payment panel. When the panel is unavailable (circuit open or service "
         "down), it shows the fallback message without breaking the transfer view. Amounts use the "
         "Indian numbering format consistently, and status colours come from one helper shared by all "
         "pages.")
    table(doc,
          ["Script", "Purpose"],
          [["npm start", "ng serve with proxy.conf.json on :4200"],
           ["npm test", "Karma/Jasmine, ChromeHeadless, single run"],
           ["npm run build", "Production bundle in dist/bank-frontoffice-ui/browser"],
           ["npm ci", "Clean, lockfile-exact install for CI/containers"]],
          [3.6, 13.4], font=8.6, first_col_bold=True)

    h2(doc, "9.5 Configuration reference")
    table(doc,
          ["Variable", "Default", "Used by / meaning"],
          [["JWT_SECRET", "dev secret (≥32 bytes)", "All JVMs; must match; startup fails if too short"],
           ["DB_URL", "jdbc:mysql://localhost:3306/bank_accounts|bank_payments", "Service schema URL"],
           ["DB_USERNAME / DB_PASSWORD", "bankuser / bankpass", "Database credentials"],
           ["KAFKA_BOOTSTRAP_SERVERS", "localhost:9092", "account-service, payment-service"],
           ["PAYMENT_SERVICE_URL", "http://localhost:8082", "account → payment Feign"],
           ["CLEARING_SERVICE_URL", "http://localhost:8090", "payment → clearing Feign"],
           ["ACCOUNT_SERVICE_URL", "http://localhost:8081", "Gateway route"],
           ["CLEARING_FAILURE_RATE", "0.0", "Simulator random 503 probability"],
           ["SEED_DATA / SEED_DEMO_DATA", "true / true", "Users and demo customers/accounts"],
           ["OUTBOX_PUBLISHER_ENABLED", "true", "Disable in unit tests"],
           ["PAYMENT_MAX_ATTEMPTS", "3", "Clearing attempts before FAILED"],
           ["PAYMENT_RETRY_BACKOFF_SECONDS", "2", "Exponential base (2 s, 4 s, 8 s)"],
           ["CORS_ALLOWED_ORIGINS", "localhost origins", "Gateway and account-service"],
           ["SERVER_PORT", "8080/8081/8082/8090", "Override a port if it is taken"],
           ["LOG_FILE", "logs/application.log", "Rolling file log location"]],
          [5.4, 6.0, 5.6], font=8.2, first_col_bold=True)

    h2(doc, "9.6 Build, run and packaging scripts")
    table(doc,
          ["Script", "What it does"],
          [["scripts/build.ps1 / .sh", "mvn clean verify (or package) and the Angular production build"],
           ["scripts/run-local.ps1 / .sh", "Starts MySQL/Kafka/clearing as needed, then the three JVMs "
                                           "with the right environment; -SkipInfra assumes infra is up"],
           ["scripts/smoke-test.ps1 / .sh", "Login → accounts → transfer → poll SAGA → payment view → "
                                            "stats; non-zero exit on failure"],
           ["scripts/package.ps1 / .sh", "Creates ../bank-frontoffice-mvp.zip with a single root folder; "
                                         "excludes target, node_modules, dist, coverage, logs, .git and "
                                         "zips"],
           ["scripts/make-readme-docx.py", "Rebuilds this Word document from the diagrams and content"]],
          [6.0, 11.0], font=8.4, first_col_bold=True)
    callout(doc, "note", "PowerShell 7 vs Windows PowerShell",
            "The .ps1 scripts use pwsh conventions. On a machine with only Windows PowerShell, run them "
            "as powershell -NoProfile -ExecutionPolicy Bypass -File scripts/<name>.ps1. The scripts do "
            "not require elevated rights; Docker commands do.")

    h2(doc, "9.7 How the build evolved")
    para(doc,
         "docs/11-development-journal.md records the work phase by phase. The main milestones were: "
         "scaffold the reactor and shared contract; implement account domain, security and ledger; add "
         "the transfer aggregate and outbox; implement the payment participant and clearing client; "
         "wire Kafka listeners, inbox and DLT; add the gateway; build the Angular app; add Resilience4j "
         "and the degradation path; write unit and integration tests; add Docker/Kubernetes assets; run "
         "the stack locally and fix real defects; then write the documentation and this Word edition.")
    table(doc,
          ["Defect found during verification", "Fix"],
          [["MySQL rejected UUID inserts (“Incorrect string value”)",
            "hibernate.type.preferred_uuid_jdbc_type: CHAR in both services"],
           ["Generic circuit-breaker fallback converted a 422 rejection into a retry",
            "Specific fallback rethrows ClearingRejectedException; retry/ignore lists exclude it"],
           ["Compose zip contained a nested folder structure", "package scripts stage a single "
                                                               "bank-frontoffice-mvp/ root"],
           ["Health probe blocked startup when Kafka was slow", "Kafka admin fail-fast=false and a short "
                                                                "operation timeout"],
           ["Integration test 401 body could not be read by HttpURLConnection",
            "JDK HttpClient in the test; gateway writes JSON errors"],
           ["Duplicate event would double-credit on redelivery", "Inbox primary key plus status-guarded "
                                                                 "transitions"]],
          [9.0, 8.0], font=8.4)

    h2(doc, "9.8 Extending the MVP")
    para(doc, "The intended extension points are deliberately small:")
    bullet(doc, "add a request record with validation, a controller method with @PreAuthorize, a service "
                "method with @Transactional, and an integration test;")
    bullet(doc, "add a SAGA event in bank-common, a new EventType, a producer call inside the business "
                "transaction and a listener with inbox dedupe; bump the topic contract additively;")
    bullet(doc, "replace the clearing simulator by changing CLEARING_SERVICE_URL and the response "
                "mapping; the circuit breaker and retry policy stay;")
    bullet(doc, "switch to an OIDC provider by replacing the JwtDecoder bean and the login endpoint, "
                "keeping roles in the same claim;")
    bullet(doc, "add a Flyway V2 migration; never edit V1 or the entities alone.")


# =========================================================================== 10 testing
def chapter_testing(doc):
    h1(doc, "10. Testing")

    h2(doc, "10.1 Strategy")
    para(doc,
         "Tests are split by cost and by what they can prove. Fast unit tests cover invariants and "
         "orchestration. HTTP integration tests boot the real application on H2 to cover validation, "
         "security and the error contract. External-service tests use WireMock so the real Feign client "
         "and Resilience4j configuration are exercised without a third party. The gateway is tested "
         "against MockWebServer. Kafka plumbing is covered by the end-to-end smoke test rather than by "
         "embedded infrastructure.")
    table(doc,
          ["Layer", "Tool", "What it proves", "Needs"],
          [["Domain unit", "JUnit 5 + AssertJ", "Invariants, rounding, state guards", "Nothing"],
           ["Service unit", "Mockito", "Orchestration, idempotency branches, compensation", "Nothing"],
           ["HTTP integration", "@SpringBootTest(RANDOM_PORT) + H2", "Validation, security, error contract, "
                                                                     "JSON shape", "Nothing"],
           ["External integration", "WireMock", "Clearing success/4xx/5xx and circuit breaker", "Nothing"],
           ["Gateway integration", "MockWebServer + Nimbus", "Routing, auth, header forwarding", "Nothing"],
           ["Frontend unit", "Karma + Jasmine + ChromeHeadless", "Auth storage, error formatting", "Chrome"],
           ["End to end", "scripts/smoke-test", "Full SAGA through Kafka and MySQL", "Running stack"]],
          [3.4, 5.2, 6.6, 1.8], font=8.2, first_col_bold=True)
    para(doc,
         "No test needs Docker, Testcontainers, a Kafka broker or a MySQL server. That is a conscious "
         "trade-off: mvn verify is reproducible on a laptop, but Kafka serialization, headers, consumer "
         "groups and DLT routing are only exercised by the end-to-end run.")

    h2(doc, "10.2 Commands")
    code(doc,
         "mvn -B verify                 # all backend unit + integration tests + JaCoCo\n"
         "mvn -B test                   # fast unit tests only\n"
         "mvn -B -pl account-service -am test\n"
         "mvn -B -pl payment-service -am -Dit.test=PaymentClearingIT verify\n"
         "cd frontend && npm ci && npm test && npm run build")
    para(doc,
         "Surefire picks up *Test; Failsafe picks up *IT. JaCoCo writes HTML and XML reports to "
         "<module>/target/site/jacoco/ during verify. The front end uses Karma with ChromeHeadless; "
         "karma.conf.js points CHROME_BIN at the installed Chrome.")

    h2(doc, "10.3 Test inventory and results")
    table(doc,
          ["Module", "Class", "Tests", "Focus"],
          [["account-service", "BankAccountTest", "7", "Debit/credit rounding, insufficient funds, "
                                                       "status and limit guards, credit on frozen account"],
           ["", "TransferTest", "5", "Legal/illegal transitions, terminal states, reference/amount"],
           ["", "JwtTokenServiceTest", "2", "Issuer/roles claims, short-secret rejection"],
           ["", "TransferServiceTest", "4", "Idempotent create, debit+ledger+outbox, insufficient funds, "
                                             "same-account rejection"],
           ["", "TransferSagaServiceTest", "5", "Completed credits target, external target not credited, "
                                                "compensation, duplicate and late events ignored"],
           ["", "AccountApiIT", "5", "401 envelope, login, wrong password, full create/open/deposit/"
                                     "transfer flow, validation errors"],
           ["payment-service", "PaymentTest", "8", "State machine, attempts, backoff, illegal transitions"],
           ["", "PaymentStateServiceTest", "7", "Claim, success outbox, permanent failure, retry, "
                                                "exhaustion, stuck recovery"],
           ["", "PaymentProcessingServiceTest", "5", "Success, rejection, transient failure, claim loss, "
                                                     "batch isolation"],
           ["", "PaymentClearingIT", "5", "WireMock: success, 422, 503 retry, circuit breaker, idempotent "
                                          "creation"],
           ["api-gateway", "GatewayRoutesIT", "5", "401 JSON, public login, token forwarding, routing, "
                                                   "wrong-secret token"],
           ["frontend", "auth.service.spec + format.spec", "8", "Session persistence/logout, status tone, "
                                                                "ApiError flattening, currency, initials"]],
          [3.0, 4.4, 1.3, 8.3], font=8.0, center_cols=(2,))
    callout(doc, "success", "Final build result",
            "mvn -B clean verify — BUILD SUCCESS. account-service: 23 unit + 5 integration tests; "
            "payment-service: 20 unit + 5 integration tests; api-gateway: 5 integration tests. "
            "Frontend: TOTAL 8 SUCCESS. JaCoCo reports generated. The run was executed after stopping "
            "all local JVMs to avoid port and database interference.")

    h2(doc, "10.4 Mocking the external web service")
    para(doc,
         "PaymentClearingIT starts WireMock on a dynamic port and injects it as clients.clearing.url. "
         "Everything else is real: the Feign client, the error decoder, the Resilience4j retry and "
         "circuit breaker, PaymentStateService, H2 and the outbox table. The stubs cover the contract "
         "that matters:")
    table(doc,
          ["Test", "Stub", "Assertion"],
          [["fundsDebitedCreatesPendingPaymentIdempotently", "—", "One payment per transfer even on "
                                                                  "redelivery"],
           ["acceptedClearingMarksPaymentSuccessfulAndEmitsCompletedEvent", "200 ACCEPTED",
            "SUCCESS, external reference stored, PAYMENT_COMPLETED outbox, Idempotency-Key = payment id"],
           ["businessRejectionFailsPaymentImmediatelyAndEmitsFailedEvent", "422",
            "FAILED immediately, PAYMENT_FAILED outbox, no retry"],
           ["transientClearingFailureSchedulesRetry", "503",
            "Back to PENDING, attempt counted, nextAttemptAt set, no failure event"],
           ["circuitBreakerOpensAfterRepeatedClearingFailuresAndFailsFast", "503",
            "Breaker opens; next call fails fast with ClearingUnavailableException"]],
          [7.2, 2.6, 7.2], font=8.0)
    para(doc,
         "The business-rejection test is a regression test for a subtle bug. A generic Resilience4j "
         "fallback used to translate ClearingRejectedException into ClearingUnavailableException, which "
         "turned a deterministic rejection into a retry. The gateway now has a more specific fallback "
         "that rethrows the rejection, and the breaker ignores it.")
    code(doc,
         "stubFor(post(urlEqualTo(\"/api/v1/clearing/payments\"))\n"
         "    .willReturn(aResponse().withStatus(422)\n"
         "        .withHeader(\"Content-Type\", \"application/json\")\n"
         "        .withBody(\"\"\"{\"status\":\"REJECTED\",\"reason\":\"BENEFICIARY_ACCOUNT_INVALID\"}\"\"\")));")

    h2(doc, "10.5 Gateway integration test")
    para(doc,
         "GatewayRoutesIT runs the real gateway with two MockWebServer instances standing in for "
         "account-service and payment-service, and signs real HS256 tokens with Nimbus. It asserts: no "
         "token → 401 JSON plus correlation id; POST /api/auth/login is public and proxied; a valid "
         "token is forwarded with Authorization and the supplied X-Correlation-Id preserved; "
         "/api/payments/** goes to payment-service; and a token signed with another secret → 401. This "
         "covers the routing table and the authentication filter without starting backends.")

    h2(doc, "10.6 End-to-end verification")
    para(doc,
         "The full stack was started with a local Kafka 3.9.1 KRaft broker, XAMPP MariaDB and the four "
         "JVMs. The smoke script performed login, account listing, transfer creation, polling and the "
         "payment view. The three recorded scenarios are:")
    table(doc,
          ["Scenario", "Reference", "Observed result"],
          [["Happy path, 125.00 from 1000000001 to 1000000002", "TRF51177942LO",
            "DEBITED → COMPLETED; payment SUCCESS, attempts 1, external ref CLR-8E23B236-974"],
           ["Business rejection, 75.00 to 9999990000", "—",
            "Clearing 422 → payment FAILED; transfer COMPENSATED after ≈6 s; source balance restored"],
           ["Transient timeout, 50.00 with beneficiary “TIMEOUT Corp”", "—",
            "Three attempts over ≈18 s, breaker OPEN, payment FAILED; COMPENSATED; balance restored"]],
          [7.6, 3.4, 6.0], font=8.2)
    para(doc,
         "This is the only test path that exercises real Kafka serialization, topic creation, consumer "
         "groups, headers and the DLT wiring. It is not part of mvn verify because it needs the running "
         "stack; scripts/smoke-test.ps1 and .sh make it repeatable.")

    h2(doc, "10.7 Coverage and known gaps")
    bullet(doc, "JaCoCo reports are generated per module; the project does not enforce a coverage "
                "threshold, because a meaningful number would need a policy decision.")
    bullet(doc, "Kafka listeners and the outbox publisher are disabled in integration test profiles; "
                "their logic is unit-tested and the wiring is smoke-tested.")
    bullet(doc, "there are no performance, load, security-scan or mutation tests in the MVP.")
    bullet(doc, "front-end tests cover the auth service and formatting helpers; page components are "
                "verified manually and by the production build (template type-checking).")
    bullet(doc, "the natural CI next step is an @EmbeddedKafka test and a compose-based smoke job; "
                "spring-kafka-test is already on the test classpath.")


# =========================================================================== 11 deployment
def chapter_deployment(doc):
    h1(doc, "11. Deployment")

    h2(doc, "11.1 Topology")
    para(doc,
         "The deployment mirrors the runtime architecture. Locally, docker compose builds five images "
         "and adds MySQL and Kafka; the same image set is described by the Kubernetes manifests. Only "
         "the frontend is published to the user; nginx proxies /api to the gateway, which is the only "
         "public API surface.")
    figure(doc, "deployment.png", "Figure 5 — Deployment topology (Docker Compose / Kubernetes)", 16.6)

    h2(doc, "11.2 Images")
    table(doc,
          ["Image", "Build context", "Runtime base", "Port"],
          [["bank/account-service:1.0.0", "repo root, docker/Dockerfile.service (MODULE=account-service)",
            "eclipse-temurin:21-jre-jammy", "8081"],
           ["bank/payment-service:1.0.0", "repo root, same Dockerfile", "same", "8082"],
           ["bank/api-gateway:1.0.0", "repo root, same Dockerfile", "same", "8080"],
           ["bank/external-clearing-simulator:1.0.0", "repo root, same Dockerfile", "same", "8090"],
           ["bank/frontend:1.0.0", "frontend/", "nginx:1.27-alpine", "80"],
           ["mysql:8.4", "official image", "—", "3306"],
           ["apache/kafka:3.9.1", "official image", "KRaft, no ZooKeeper", "9092"]],
          [6.0, 5.6, 4.0, 1.4], font=8.0, center_cols=(3,))
    para(doc,
         "The backend Dockerfile is multi-stage: a Maven/Temurin build stage copies the reactor POMs "
         "first, runs dependency:go-offline, copies sources, and packages the selected module with -am "
         "so bank-common is built too. The runtime stage uses a JRE, runs as a non-root app user, "
         "includes curl for health checks, sets TZ=UTC and MaxRAMPercentage=75, and uses a graceful "
         "shutdown. The frontend image builds with Node 22 and serves the bundle with nginx, which "
         "handles deep links, long-lived asset caching, /api proxying and /healthz.")

    h2(doc, "11.3 Docker Compose")
    table(doc,
          ["Service", "Host port", "Depends on", "Health check"],
          [["mysql", "3306", "—", "mysqladmin ping"],
           ["kafka", "9092", "—", "kafka-broker-api-versions.sh"],
           ["external-clearing-simulator", "8090", "—", "/actuator/health"],
           ["account-service", "8081", "mysql, kafka healthy", "/actuator/health/readiness"],
           ["payment-service", "8082", "mysql, kafka, clearing healthy", "readiness"],
           ["api-gateway", "8080", "account, payment healthy", "readiness"],
           ["frontend", "4200 → 80", "gateway healthy", "nginx /healthz"]],
          [6.0, 3.0, 5.2, 3.0], font=8.4, center_cols=(1,))
    para(doc,
         "Named volumes mysql-data and kafka-data persist state; down -v deletes them. "
         "infra/mysql/init/01-databases.sql creates both schemas and bankuser/bankpass. Health-based "
         "depends_on ensures MySQL and Kafka are ready before the JVMs start, while the applications "
         "still tolerate slow dependencies (non-fatal Kafka admin, Hikari retries, outbox retries).")
    code(doc,
         "cp .env.example .env\n"
         "docker compose up -d --build\n"
         "docker compose ps                  # wait for healthy\n"
         "docker compose logs -f account-service payment-service")

    h2(doc, "11.4 Kubernetes")
    table(doc,
          ["File", "Contents"],
          [["namespace.yaml", "Namespace bank-frontoffice"],
           ["config.yaml", "ConfigMap bank-config and Secret bank-secrets"],
           ["mysql.yaml", "Headless Service + StatefulSet, 5Gi PVC, init SQL ConfigMap"],
           ["kafka.yaml", "Headless Service + StatefulSet, single-node KRaft, 5Gi PVC"],
           ["apps.yaml", "Deployments and Services for the two services, clearing simulator and gateway"],
           ["frontend.yaml", "nginx Deployment and Service on port 80"],
           ["ingress.yaml", "nginx Ingress for bank.local → frontend"],
           ["kustomization.yaml", "Applies everything with the namespace and common labels"]],
          [4.0, 13.0], font=8.5, first_col_bold=True)
    para(doc,
         "Every workload is replicas: 1 with readiness/liveness probes and CPU/memory requests and "
         "limits. The gateway waits 20 s before readiness; the business services 35 s because Flyway and "
         "Kafka group joins are not instant. MySQL and Kafka use PVCs and become ready first. Deploy "
         "with kubectl apply -k k8s, or use the ingress after mapping bank.local to 127.0.0.1. Without "
         "an ingress controller, port-forward the frontend and gateway:")
    code(doc,
         "kubectl apply -k k8s\n"
         "kubectl -n bank-frontoffice get pods -w\n"
         "kubectl -n bank-frontoffice port-forward svc/frontend 4200:80\n"
         "kubectl -n bank-frontoffice port-forward svc/api-gateway 8080:8080")
    para(doc,
         "Images must be visible to the cluster: Docker Desktop shares the image store; kind uses kind "
         "load docker-image; minikube uses minikube image load. A real cluster needs a registry and "
         "updated image fields. Change bank-secrets before sharing the cluster, then rollout restart.")

    h2(doc, "11.5 Verification status")
    callout(doc, "danger", "Docker and Kubernetes were not executed here",
            "The Dockerfiles, compose file and manifests are complete and syntactically consistent, but "
            "the build machine had no running Docker engine. Image builds, compose health ordering, "
            "persistent volumes and Kubernetes rollout are therefore provided, not verified. Everything "
            "else — JVM startup, MySQL schema, Kafka flow, compensation — was verified with host "
            "processes (chapter 10). Treat the first container run as a deployment test, not a "
            "formality.")

    h2(doc, "11.6 Operational notes")
    bullet(doc, "images run as non-root with a JRE only; container memory limits are respected via "
                "MaxRAMPercentage.")
    bullet(doc, "secrets are environment variables in compose and a Kubernetes Secret in k8s; both are "
                "demo values and visible to anyone with API access. Use Docker secrets or an external "
                "secret manager for anything shared.")
    bullet(doc, "Kafka is PLAINTEXT and MySQL is published on the host; do not expose these ports on an "
                "untrusted network.")
    bullet(doc, "the topology is single-replica. Scaling the services requires thinking about consumer "
                "groups (safe), breaker state per instance (not shared) and the single MySQL instance.")
    bullet(doc, "readiness probes are the correct rollout gate; do not replace them with a TCP check, "
                "because Flyway and Kafka group join happen after the port opens.")


# =========================================================================== 12 runbook
def chapter_runbook(doc):
    h1(doc, "12. Running the application")

    para(doc,
         "This chapter is the practical runbook used for the verified local run. It assumes Windows "
         "with the tools under E:\\software\\Java and MySQL under E:\\software\\xampp, and notes the "
         "bash/macOS equivalents. Every step is idempotent enough to repeat after a failure.")

    h2(doc, "12.1 Prerequisites")
    table(doc,
          ["Tool", "Version", "Check"],
          [["JDK (Temurin)", "21.x", "java -version"],
           ["Maven", "3.9.9", "mvn -v"],
           ["Node.js / npm", "22.x / 10.x", "node -v; npm -v"],
           ["MySQL or XAMPP MariaDB", "8.0+ (8.4 target)", "mysql --version"],
           ["Kafka", "3.9.x KRaft", "kafka-topics.bat --bootstrap-server localhost:9092 --list"],
           ["Chrome", "recent", "needed for Karma"],
           ["Docker Desktop / kubectl", "optional", "docker version; kubectl version --client"]],
          [5.0, 4.4, 7.6], font=8.6)
    para(doc,
         "Ports 8080, 8081, 8082, 8090, 9092, 3306 and 4200 must be free. Override SERVER_PORT for a "
         "service and the matching *_URL variables if something else uses a port. No Eureka, config "
         "server or cloud account is required.")

    h2(doc, "12.2 Step 1 — database")
    para(doc, "Option A, the existing XAMPP installation (used for the verified run):")
    code(doc,
         "E:\\software\\xampp\\mysql\\bin\\mysqld.exe --console\n"
         "# second terminal\n"
         "E:\\software\\xampp\\mysql\\bin\\mysql.exe -u root -p < infra\\mysql\\init\\01-databases.sql")
    para(doc,
         "Option B, MySQL in Docker: docker compose up -d mysql. The init script is mounted at "
         "/docker-entrypoint-initdb.d and runs on first initialisation only; change the script and "
         "remove the volume (down -v) to re-run it. Verify with "
         "mysql -u bankuser -pbankpass -e \"SHOW DATABASES;\" — bank_accounts and bank_payments must "
         "exist. Flyway creates all tables; do not create them by hand.")
    callout(doc, "warn", "MariaDB workaround used on this machine",
            "The bundled XAMPP server is MariaDB 10.4, not MySQL 8.4, and its grant tables were corrupt "
            "(ERROR 1034: Index for table 'db' is corrupt), so bankuser could not be granted access. "
            "The stack was started with --spring.datasource.username=root --spring.datasource.password= "
            "(empty root password). This is a local workaround, not a recommendation. On a clean MySQL, "
            "use bankuser/bankpass and do not pass those flags. In PowerShell, setting DB_PASSWORD to an "
            "empty string removes the variable and the YAML default wins — use the command-line argument "
            "instead.")

    h2(doc, "12.3 Step 2 — Kafka")
    para(doc, "Docker option (recommended when an engine is available):")
    code(doc, "docker compose up -d kafka\ndocker compose ps kafka        # wait for healthy")
    para(doc, "Local KRaft broker under E:\\software\\Java:")
    code(doc,
         "cd E:\\software\\Java\\kafka_2.13-3.9.1\n"
         "bin\\windows\\kafka-storage.bat random-uuid\n"
         "bin\\windows\\kafka-storage.bat format -t <uuid> -c config\\kraft\\server.properties\n"
         "bin\\windows\\kafka-server-start.bat config\\kraft\\server.properties\n"
         "bin\\windows\\kafka-topics.bat --bootstrap-server localhost:9092 --list")
    para(doc,
         "The applications create bank.saga.events and bank.saga.events.dlt on startup. If Kafka is "
         "absent, startup still succeeds (non-fatal admin) and the outbox retains events until the "
         "broker is reachable.")

    h2(doc, "12.4 Step 3 — build")
    code(doc,
         "cd E:\\source-tree\\common\\java-projects\\springMsKafkaDocker\n"
         "mvn -B clean package -DskipTests\n"
         "cd frontend; npm ci; npm run build; cd ..")
    para(doc,
         "Use mvn -B clean verify instead when you want the full test suite and JaCoCo reports. The "
         "first build downloads the Spring and npm dependency trees and takes several minutes.")

    h2(doc, "12.5 Step 4 — environment")
    para(doc,
         "Every property has a development default, but the JWT secret must be identical in all JVMs "
         "and at least 32 bytes. The verified local run used these values:")
    code(doc,
         "$env:JWT_SECRET = 'bfo-local-dev-jwt-secret-change-me-in-production-0123456789'\n"
         "$env:KAFKA_BOOTSTRAP_SERVERS = 'localhost:9092'\n"
         "$env:DB_URL = 'jdbc:mysql://localhost:3306/bank_accounts?useSSL=false&allowPublicKeyRetrieval=true&serverTimezone=UTC'\n"
         "$env:DB_USERNAME = 'bankuser'\n"
         "$env:DB_PASSWORD = 'bankpass'\n"
         "$env:PAYMENT_SERVICE_URL = 'http://localhost:8082'\n"
         "$env:CLEARING_SERVICE_URL = 'http://localhost:8090'")
    para(doc,
         "For payment-service set DB_URL to bank_payments. For the gateway set ACCOUNT_SERVICE_URL and "
         "PAYMENT_SERVICE_URL. Environment variables are per shell on Windows; the run-local script "
         "opens one window per process so the values do not collide.")

    h2(doc, "12.6 Step 5 — start the backend")
    para(doc, "Start each process in its own terminal, in any order:")
    code(doc,
         "java -jar external-clearing-simulator\\target\\external-clearing-simulator-1.0.0.jar\n"
         "java -jar account-service\\target\\account-service-1.0.0.jar\n"
         "java -jar payment-service\\target\\payment-service-1.0.0.jar\n"
         "java -jar api-gateway\\target\\api-gateway-1.0.0.jar")
    para(doc,
         "Or let the script do it: powershell -NoProfile -ExecutionPolicy Bypass -File "
         "scripts\\run-local.ps1 -SkipInfra (add -SkipInfra only when MySQL/Kafka are already running). "
         "On PowerShell 7 the same script runs as pwsh scripts/run-local.ps1. Wait for "
         "http://localhost:8080/actuator/health to report UP before using the UI.")
    para(doc, "Quick API check:")
    code(doc,
         "curl -s http://localhost:8080/actuator/health\n"
         "curl -s -X POST http://localhost:8080/api/auth/login -H \"Content-Type: application/json\" "
         "-d '{\"username\":\"teller1\",\"password\":\"Teller@123\"}'")

    h2(doc, "12.7 Step 6 — start the front end")
    code(doc,
         "cd frontend\n"
         "npm ci\n"
         "npm start            # ng serve on http://localhost:4200, /api proxied to :8080")
    para(doc,
         "Open http://localhost:4200 and sign in as teller1 / Teller@123. The dev server proxy means no "
         "CORS setup is needed. For the container topology, nginx serves the built bundle on port 4200 "
         "and proxies /api itself.")

    h2(doc, "12.8 Step 7 — demo script")
    table(doc,
          ["Goal", "Action", "Expected"],
          [["Happy path", "Transfer 125.00 from 1000000001 to 1000000002 in the UI or smoke script",
            "DEBITED → COMPLETED; payment SUCCESS; target credited"],
           ["Business rejection", "Transfer to 9999990000 (ends 0000)",
            "Payment FAILED (422); transfer COMPENSATED; source restored"],
           ["Transient failure", "Beneficiary name contains TIMEOUT",
            "3 attempts, breaker opens, COMPENSATED; source restored"],
           ["Manager actions", "Sign in as manager1 and freeze an account",
            "Allowed for MANAGER; teller gets 403"],
           ["Degradation", "Stop payment-service, open a transfer",
            "Payment panel shows unavailable; transfer page still works"]],
          [3.4, 7.2, 6.4], font=8.3, first_col_bold=True)
    para(doc,
         "The smoke script automates the first three checks: powershell -NoProfile -ExecutionPolicy "
         "Bypass -File scripts\\smoke-test.ps1. Use -TargetAccount 1000000000 to force a rejection. It "
         "exits non-zero if any HTTP call fails.")

    h2(doc, "12.9 All-in-one Docker")
    code(doc,
         "cp .env.example .env\n"
         "docker compose up -d --build\n"
         "docker compose ps\n"
         "# UI http://localhost:4200 (teller1 / Teller@123)\n"
         "# gateway http://localhost:8080, clearing http://localhost:8090")
    para(doc,
         "This path builds the same five images described in chapter 11. It was not executed here "
         "because the Docker engine was unavailable; the host-process path above was.")

    h2(doc, "12.10 Stop and reset")
    code(doc,
         "# host processes: Ctrl+C in each terminal\n"
         "docker compose down          # keep data\n"
         "docker compose down -v       # delete MySQL and Kafka volumes\n"
         "# reset app data only: drop both schemas, re-run infra/mysql/init/01-databases.sql,\n"
         "# restart services; Flyway and the seeder rebuild everything")
    para(doc,
         "The seeder is idempotent per row: users by username, customers by customer number, accounts by "
         "account number. A failed half-run converges on the next start rather than depending on empty "
         "tables.")


# =========================================================================== 13 troubleshooting
def chapter_troubleshooting(doc):
    h1(doc, "13. Troubleshooting")

    para(doc,
         "These are the failures actually encountered while building and running the project, plus the "
         "ones a new environment is most likely to hit. The expanded chapter is docs/12-troubleshooting.md.")
    table(doc,
          ["Symptom", "Likely cause", "Fix"],
          [["Port already in use on startup", "Another JVM, Kafka or MySQL is running",
            "Stop it, or set SERVER_PORT and the matching *_URL; check netstat -ano | findstr :8081"],
           ["MySQL “Incorrect string value: '\\xAC\\xED…' for column 'id'”",
            "Hibernate binds UUID as BINARY(16) but the column is CHAR(36)",
            "Keep hibernate.type.preferred_uuid_jdbc_type: CHAR in both services; recreate the schema "
            "if it was altered"],
           ["“Public Key Retrieval is not allowed”", "MySQL 8 caching_sha2_password over plain TCP",
            "Add allowPublicKeyRetrieval=true to the JDBC URL (already the default)"],
           ["Access denied for bankuser", "MariaDB grant tables or missing init script",
            "Run infra/mysql/init/01-databases.sql; on the dev machine use the documented root/empty "
            "workaround"],
           ["Flyway validation error after schema experiments", "Changed an applied migration or the "
                                                                "history table is stale",
            "Restore the migration; drop and recreate the local schema for a clean demo"],
           ["Transfer stays DEBITED", "Kafka down, outbox not publishing, or payment-service down",
            "Check outbox_event.published_at/attempts, the topic, consumer groups and payment logs"],
           ["Payment stays PROCESSING", "JVM crashed during the clearing call",
            "Wait for the 5-minute stuck recovery or restart; nextAttemptAt drives the retry"],
           ["Circuit breaker stays OPEN during a demo", "Previous failures within the window",
            "Wait 15 s (clearing) or 10 s (paymentQuery); POST /api/v1/clearing/reset; lower the failure "
            "rate"],
           ["All UI calls return 401", "JWT secret mismatch between JVMs or expired token",
            "Set the same JWT_SECRET everywhere; sign in again"],
           ["403 on a manager action", "Token has TELLER role", "Sign in as manager1 or admin"],
           ["CORS error in the browser", "Calling the gateway directly from another origin",
            "Use the dev proxy or nginx same-origin path; extend CORS_ALLOWED_ORIGINS"],
           ["npm test cannot find Chrome", "CHROME_BIN not set",
            "Set CHROME_BIN to chrome.exe or use the karma.conf.js detection"],
           ["pwsh is not recognised", "Only Windows PowerShell is installed",
            "powershell -NoProfile -ExecutionPolicy Bypass -File scripts\\<name>.ps1"],
           ["Docker build cannot connect", "Docker engine not running",
            "Start Docker Desktop; the app itself does not need Docker for mvn verify"]],
          [5.2, 5.2, 6.6], font=7.9)
    callout(doc, "note", "Reading the right log",
            "Each service logs to the console and to logs/application.log. Correlation ids connect a "
            "browser request to the account transaction, the outbox row, the Kafka event and the payment "
            "attempt. Start with the correlation id from the API error body, then grep all four logs.")


# =========================================================================== 14 appendices
def chapter_appendices(doc):
    h1(doc, "14. Appendices")

    h2(doc, "Appendix A — API summary")
    para(doc,
         "All paths are through the gateway on :8080 and require a Bearer token except login and "
         "health. Full payloads are in docs/03-api-reference.md and in each service's Swagger UI.")
    table(doc,
          ["Group", "Endpoints"],
          [["Auth", "POST /api/auth/login (public); GET /api/auth/me"],
           ["Customers", "GET /api/customers; GET /api/customers/{id}; POST; PUT /{id}; "
                         "PATCH /{id}/status (manager/admin)"],
           ["Accounts", "GET /api/accounts; GET /{number}; POST; POST /{number}/deposit; "
                        "POST /{number}/withdraw; GET /{number}/transactions; "
                        "PATCH /{number}/status (manager/admin)"],
           ["Transfers", "POST /api/transfers (Idempotency-Key); GET /{id}; GET /?status=&accountNumber=; "
                         "GET /{id}/payment"],
           ["Payments", "GET /api/payments; GET /{id}; GET /by-transfer/{transferId}; GET /stats"],
           ["Clearing simulator", "POST /api/v1/clearing/payments; GET /stats; POST /chaos; POST /reset"],
           ["Actuator", "/actuator/health[/readiness|liveness]; /actuator/metrics; "
                        "/actuator/prometheus; /actuator/circuitbreakers"],
           ["OpenAPI", "/v3/api-docs; /swagger-ui/index.html (per service, direct port)"]],
          [4.0, 13.0], font=8.3, first_col_bold=True)

    h2(doc, "Appendix B — Error codes")
    table(doc,
          ["Code", "HTTP", "Meaning"],
          [["VALIDATION_FAILED", "400", "Request body or parameters failed bean validation"],
           ["INVALID_CREDENTIALS", "401", "Bad username or password"],
           ["UNAUTHENTICATED", "401", "Missing, expired or invalid token"],
           ["ACCESS_DENIED", "403", "Authenticated but role not allowed"],
           ["RESOURCE_NOT_FOUND", "404", "Unknown customer, account, transfer or payment"],
           ["DUPLICATE_RESOURCE", "409", "Duplicate email/account/customer number"],
           ["ACCOUNT_NOT_ACTIVE", "409", "Frozen or closed account used for money movement"],
           ["INVALID_TRANSFER_STATE", "409", "Transition not allowed from the current state"],
           ["IDEMPOTENCY_CONFLICT", "409", "Same key reused with a different payload (extension)"],
           ["INSUFFICIENT_FUNDS", "422", "Withdrawal or debit exceeds the balance"],
           ["CURRENCY_MISMATCH", "422", "Request, source and target currency differ"],
           ["LIMIT_EXCEEDED", "422", "Per-transfer/daily limit exceeded"],
           ["PAYMENT_REJECTED", "422", "Clearing house rejected the payment"],
           ["EXTERNAL_SERVICE_ERROR", "502", "Upstream returned an unusable response"],
           ["SERVICE_UNAVAILABLE", "503", "Dependency unavailable"],
           ["CIRCUIT_OPEN", "503", "Resilience4j circuit is open"],
           ["INTERNAL_ERROR", "500", "Unexpected failure; details are not leaked"]],
          [5.0, 1.6, 10.4], font=8.3, center_cols=(1,), first_col_bold=True)

    h2(doc, "Appendix C — Seed data")
    table(doc,
          ["Username", "Password", "Role", "Full name"],
          [["teller1", "Teller@123", "TELLER", "Priya Sharma"],
           ["manager1", "Manager@123", "MANAGER", "Rahul Verma"],
           ["admin", "Admin@123", "ADMIN", "Administrator"]],
          [3.6, 3.8, 3.2, 6.4], font=8.6, center_cols=(1, 2))
    table(doc,
          ["Account", "Customer", "Type", "Opening balance", "Limit"],
          [["1000000001", "Aarav Mehta", "CURRENT", "250,000.00", "500,000.00"],
           ["1000000002", "Diya Nair", "SAVINGS", "125,000.50", "100,000.00"],
           ["1000000003", "Rohan Iyer", "SAVINGS", "80,000.00", "100,000.00"]],
          [3.2, 4.6, 2.8, 3.6, 2.8], font=8.6, center_cols=(2, 3, 4))
    para(doc,
         "All amounts are INR and all accounts start ACTIVE with an opening DEPOSIT ledger entry. Set "
         "SEED_DATA=false to skip staff users and SEED_DEMO_DATA=false to skip demo customers/accounts. "
         "Seeding never duplicates a row across restarts.")

    h2(doc, "Appendix D — Deliverables and packaging")
    para(doc,
         "The repository contains the full source, tests, scripts, docs and deployment assets. The zip "
         "is produced by scripts/package.ps1 or scripts/package.sh at "
         "E:\\source-tree\\common\\java-projects\\bank-frontoffice-mvp.zip with a single "
         "bank-frontoffice-mvp/ root folder. Generated build output and local state are excluded: "
         "target, node_modules, .angular, dist, coverage, logs, .git, *.log and nested zips.")
    table(doc,
          ["Deliverable", "Location"],
          [["Two business services", "account-service/, payment-service/"],
           ["Shared contract", "bank-common/"],
           ["Gateway and clearing simulator", "api-gateway/, external-clearing-simulator/"],
           ["Angular SPA", "frontend/"],
           ["Persistence and infrastructure", "infra/, docker-compose.yml"],
           ["Container and Kubernetes assets", "docker/, k8s/"],
           ["Build, run, smoke and packaging", "scripts/"],
           ["Markdown documentation", "docs/01–12"],
           ["This document", "docs/Readme.docx"],
           ["Diagram sources and renders", "docs/diagrams/"],
           ["Runnable zip", "../bank-frontoffice-mvp.zip"]],
          [6.4, 10.6], font=8.4, first_col_bold=True)

    h2(doc, "Appendix E — Glossary")
    table(doc,
          ["Term", "Meaning in this project"],
          [["SAGA", "A sequence of local transactions with compensating actions; here choreographed over "
                    "Kafka with no central orchestrator."],
           ["Choreography", "Each participant reacts to events and emits its own; there is no conductor "
                            "service."],
           ["Transactional outbox", "An outbox_event row written in the same transaction as the domain "
                                    "change, then relayed to Kafka by a poller."],
           ["Inbox", "The processed_event table whose primary key deduplicates consumed events."],
           ["Idempotency key", "A caller-supplied unique key that makes a repeated HTTP create or a "
                               "clearing call safe."],
           ["Compensation", "The business action that reverses a previous step; here crediting the "
                            "source account back."],
           ["DLT", "Dead-letter topic bank.saga.events.dlt for messages that cannot be processed after "
                   "retries."],
           ["Circuit breaker", "A Resilience4j state machine (CLOSED/OPEN/HALF_OPEN) that stops calls to "
                               "a failing dependency."],
           ["KRaft", "Kafka's built-in consensus mode, replacing ZooKeeper; used by the 3.9 broker."],
           ["JWT", "JSON Web Token; HS256, issuer bank-auth, roles claim, one-hour lifetime."],
           ["Flyway", "Migration tool that owns the MySQL schema; Hibernate does not create tables in "
                      "production."],
           ["H2 / WireMock", "In-memory database and HTTP stub server used to keep tests free of "
                             "external infrastructure."]],
          [4.0, 13.0], font=8.3, first_col_bold=True)

    para(doc, "— End of document —", align=WD_ALIGN_PARAGRAPH.CENTER, italic=True,
         color=MUTED, space_before=18)


# =========================================================================== main
def main():
    doc = Document()
    core = doc.core_properties
    core.title = "Bank Front Office MVP — Design & Implementation Guide"
    core.subject = "Requirements, architecture, implementation, testing and deployment of a two-service bank front office"
    core.author = "Bank Front Office engineering"
    core.keywords = "Spring Boot, Kafka, SAGA, Angular, JWT, MySQL, Resilience4j, Docker, Kubernetes"
    core.comments = "Generated from the verified repository at java-projects/springMsKafkaDocker"
    core.category = "Engineering documentation"

    setup_styles(doc)
    setup_page(doc)
    cover(doc)
    doc.add_page_break()
    document_control(doc)
    contents(doc)

    chapter_intro(doc)
    chapter_requirements(doc)
    chapter_architecture(doc)
    chapter_components(doc)
    chapter_data(doc)
    chapter_saga(doc)
    chapter_security(doc)
    chapter_resilience(doc)
    chapter_implementation(doc)
    chapter_testing(doc)
    chapter_deployment(doc)
    chapter_runbook(doc)
    chapter_troubleshooting(doc)
    chapter_appendices(doc)

    # ask Word to refresh the TOC and page fields when the file is opened
    settings = doc.settings.element
    settings.append(el("w:updateFields", **{"w:val": "true"}))

    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(OUT))
    print(f"wrote {OUT} ({OUT.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
