"""Render a generated SRS as a calm, print-ready Word document (A4)."""
import io
import math
import re

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor

SOURCE_LABELS = {"Original request": "Your request", "Client answer": "Your answer", "To be confirmed": "To be confirmed", "Added manually": "Added by you"}
INK = RGBColor(0x1F, 0x28, 0x22)
MUTED = RGBColor(0x6A, 0x75, 0x6F)
ACCENT = RGBColor(0x2F, 0x6B, 0x5B)
LINE_HEX = "E1E7E1"
HEADER_FILL = "EAF1EC"
OPEN_FILL = "FBF1DE"
ZEBRA_FILL = "F7F9F6"

WIDTHS_MM = [18, 62, 24, 15, 47]  # 166 mm = A4 minus 22 mm margins
BAD_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


def _clean(value):
    return BAD_CHARS.sub("", str(value if value is not None else ""))


def _shade(cell, hex_fill):
    props = cell._tc.get_or_add_tcPr()
    for existing in props.findall(qn("w:shd")):
        props.remove(existing)
    shade = OxmlElement("w:shd")
    shade.set(qn("w:val"), "clear")
    shade.set(qn("w:color"), "auto")
    shade.set(qn("w:fill"), hex_fill)
    props.append(shade)


def _repeat_header(row):
    props = row._tr.get_or_add_trPr()
    flag = OxmlElement("w:tblHeader")
    flag.set(qn("w:val"), "true")
    props.append(flag)


def _no_split(row):
    props = row._tr.get_or_add_trPr()
    props.append(OxmlElement("w:cantSplit"))


def _table_borders(table):
    props = table._tbl.tblPr
    for existing in props.findall(qn("w:tblBorders")):
        props.remove(existing)
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        element = OxmlElement(f"w:{edge}")
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), "4")
        element.set(qn("w:space"), "0")
        element.set(qn("w:color"), LINE_HEX)
        borders.append(element)
    props.insert_element_before(borders, "w:shd", "w:tblLayout", "w:tblCellMar", "w:tblLook")


def _cell_margins(table, top=70, bottom=70, left=100, right=100):
    props = table._tbl.tblPr
    margins = OxmlElement("w:tblCellMar")
    for side, value in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        element = OxmlElement(f"w:{side}")
        element.set(qn("w:w"), str(value))
        element.set(qn("w:type"), "dxa")
        margins.append(element)
    props.insert_element_before(margins, "w:tblLook", "w:tblCaption", "w:tblDescription")


def _write(cell, text, size=9, bold=False, italic=False, color=None):
    paragraph = cell.paragraphs[0]
    paragraph.paragraph_format.space_after = Pt(0)
    paragraph.paragraph_format.space_before = Pt(0)
    run = paragraph.add_run(_clean(text))
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if color:
        run.font.color.rgb = color
    return paragraph


def _table(document, headers, widths):
    table = document.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    _table_borders(table)
    _cell_margins(table)
    for index, width in enumerate(widths):
        table.columns[index].width = Mm(width)
    for index, header in enumerate(headers):
        cell = table.rows[0].cells[index]
        cell.width = Mm(widths[index])
        _shade(cell, HEADER_FILL)
        _write(cell, header, size=8.5, bold=True, color=INK)
    _repeat_header(table.rows[0])
    return table


def _add_row(table, values, widths, fills=None):
    row = table.add_row()
    _no_split(row)
    for index, value in enumerate(values):
        cell = row.cells[index]
        cell.width = Mm(widths[index])
        if fills and fills[index]:
            _shade(cell, fills[index])
    return row


def _rule(document):
    paragraph = document.add_paragraph()
    paragraph.paragraph_format.space_before = Pt(12)
    paragraph.paragraph_format.space_after = Pt(2)
    props = paragraph._p.get_or_add_pPr()
    borders = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "6")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), LINE_HEX)
    borders.append(bottom)
    props.append(borders)


def _field(paragraph, instruction):
    def append(element):
        run = paragraph.add_run()
        run.font.size = Pt(8)
        run.font.color.rgb = MUTED
        run._r.append(element)

    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    append(begin)
    text = OxmlElement("w:instrText")
    text.set(qn("xml:space"), "preserve")
    text.text = f" {instruction} "
    append(text)
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    append(separate)
    placeholder = OxmlElement("w:t")
    placeholder.text = "1"
    append(placeholder)
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    append(end)


def _footer(section):
    paragraph = section.footer.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run("BriefReady  \u00b7  Page ")
    run.font.size, run.font.color.rgb = Pt(8), MUTED
    _field(paragraph, "PAGE")
    middle = paragraph.add_run(" of ")
    middle.font.size, middle.font.color.rgb = Pt(8), MUTED
    _field(paragraph, "NUMPAGES")


def _style_document(document):
    normal = document.styles["Normal"]
    normal.font.name, normal.font.size, normal.font.color.rgb = "Arial", Pt(10.5), INK
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), "Arial")
    normal.paragraph_format.space_after = Pt(5)
    normal.paragraph_format.line_spacing = 1.12

    for name, size, bold in (("Title", 32, False), ("Heading 1", 15, True), ("Heading 2", 12, True)):
        style = document.styles[name]
        style.font.name = "Times New Roman"
        style.font.size = Pt(size)
        style.font.bold = bold
        style.font.color.rgb = INK
        fonts = style.element.rPr.rFonts
        for key in ("w:ascii", "w:hAnsi", "w:eastAsia"):
            fonts.set(qn(key), "Times New Roman")
        for key in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
            fonts.attrib.pop(qn(key), None)
    title_style = document.styles["Title"]
    borders = title_style.element.pPr.find(qn("w:pBdr")) if title_style.element.pPr is not None else None
    if borders is not None:
        title_style.element.pPr.remove(borders)
    document.styles["Heading 1"].paragraph_format.space_before = Pt(18)
    document.styles["Heading 1"].paragraph_format.space_after = Pt(6)
    document.styles["Heading 1"].paragraph_format.keep_with_next = True


def _cover(document, srs, meta):
    brand = document.add_paragraph()
    brand.paragraph_format.space_after = Pt(0)
    run = brand.add_run("BRIEFREADY  \u00b7  REQUIREMENTS BRIEF")
    run.font.size, run.bold, run.font.color.rgb = Pt(9), True, ACCENT

    title = document.add_paragraph(style="Title")
    title.paragraph_format.space_before = Pt(130)
    title.paragraph_format.space_after = Pt(8)
    title.add_run(_clean(srs.get("title") or "Requirements Specification"))

    if srs.get("subtitle"):
        subtitle = document.add_paragraph()
        subtitle.paragraph_format.space_after = Pt(14)
        run = subtitle.add_run(_clean(srs["subtitle"]))
        run.italic, run.font.size, run.font.color.rgb = True, Pt(11.5), MUTED

    meta_line = document.add_paragraph()
    meta_line.paragraph_format.space_after = Pt(4)
    bits = [str(meta.get("category", "project")).title(), f"Version {meta.get('version', '0.1')}", meta.get("status", "Draft"), meta.get("date", "")]
    run = meta_line.add_run("  \u00b7  ".join(_clean(bit) for bit in bits if bit))
    run.font.size, run.font.color.rgb = Pt(9), MUTED
    _rule(document)


def _week_range(phase):
    start = phase.get("start", 0)
    weeks = phase.get("weeks", 0)
    first = int(start) + 1
    last = max(first, int(math.ceil(start + weeks)))
    return f"Wk {first}" if first == last else f"Wk {first}-{last}"


def _timeline(document, timeline):
    label = document.add_paragraph()
    label.paragraph_format.space_before = Pt(6)
    text = f"Indicative {timeline.get('total', 0)}-week plan"
    if timeline.get("deadlineLabel"):
        text += f" to {timeline['deadlineLabel']}"
    run = label.add_run(_clean(text))
    run.bold, run.font.size = True, Pt(10)

    widths = [110, 28, 28]
    table = _table(document, ["Phase", "Weeks", "Duration"], widths)
    for index, phase in enumerate(timeline.get("phases", [])):
        zebra = ZEBRA_FILL if index % 2 else None
        row = _add_row(table, ["", "", ""], widths, [zebra, zebra, zebra])
        _write(row.cells[0], phase.get("name", ""), size=9)
        _write(row.cells[1], _week_range(phase), size=8, color=MUTED)
        _write(row.cells[2], f"{phase.get('weeks', 0)} wk", size=8, color=MUTED)

    for assumption in timeline.get("assumptions", []):
        paragraph = document.add_paragraph(_clean(assumption), style="List Bullet")
        paragraph.paragraph_format.space_after = Pt(1)
    document.add_paragraph()


def _inr(value):
    try:
        number = str(int(round(float(value))))
    except (TypeError, ValueError):
        return _clean(value)
    if len(number) <= 3:
        return "Rs " + number
    head, tail = number[:-3], number[-3:]
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    if head:
        parts.insert(0, head)
    return "Rs " + ",".join(parts) + "," + tail


def _n(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return _clean(value)
    return f"{number:g}" if number == int(number) else f"{number:.1f}"


def _estimate(document, estimate):
    heading = document.add_heading("Cost estimate", level=1)
    heading.paragraph_format.page_break_before = True
    document.add_paragraph(_clean(f"{estimate.get('method', 'Function Point Analysis')}. {estimate.get('disclaimer', '')}"))

    fp = estimate.get("functionPoints") or {}
    effort = estimate.get("effort") or {}
    duration = estimate.get("duration") or {}
    cost = estimate.get("cost") or {}
    confidence = estimate.get("confidence") or {}
    budget = estimate.get("budget") or {}
    schedule = estimate.get("schedule") or {}
    fit = estimate.get("fit") or {}
    budget_fit = fit.get("budget") or {}
    schedule_fit = fit.get("schedule") or {}
    fit_labels = {
        "fits": "Fits", "tight": "Tight", "over": "Over budget", "not_stated": "Not stated",
        "no_ceiling": "No ceiling", "conflict": "Conflicting ceilings", "unparsed": "Not understood",
        "no_baseline": "No baseline",
    }
    rows = [
        ("Method", estimate.get("method", "")),
        ("Unadjusted function points (UFP)", _n(fp.get("unadjusted", 0))),
        ("Value adjustment factor (VAF)", f"{_n(fp.get('vaf', 0))} (TDI {estimate.get('tdi', 0)})"),
        ("Adjusted function points (AFP)", _n(fp.get("adjusted", 0))),
        ("Effort (likely)", f"{_n(effort.get('likely', 0))} h (range {_n(effort.get('low', 0))}-{_n(effort.get('high', 0))} h)"),
        ("Duration (likely)", f"{_n(duration.get('likely', 0))} weeks (range {_n(duration.get('low', 0))}-{_n(duration.get('high', 0))} weeks); {_n(duration.get('teamSize', 1))} {'person' if duration.get('teamSize', 1) == 1 else 'people'} x {_n(duration.get('hoursPerWeek', 0))} h/week"),
        ("Cost (INR, incl. contingency)", f"{_inr(cost.get('low', 0))} - {_inr(cost.get('high', 0))}; likely {_inr(cost.get('likely', 0))}"),
        ("Confidence", f"{str(confidence.get('level', '')).title()} (readiness {confidence.get('score', 0)}%) - {confidence.get('note', '')}"),
        ("Budget check", budget.get("message", "")),
        ("Schedule check", schedule.get("message", "")),
    ]
    if budget_fit:
        status = "Over" if budget_fit.get("status") == "over" else fit_labels.get(budget_fit.get("status"), str(budget_fit.get("status", "")))
        parts = []
        if budget_fit.get("ceiling"):
            parts.append(f"{_n(budget_fit.get('affordableHours', 0))} h affordable vs {_n(budget_fit.get('currentHours', 0))} h estimated")
        if budget_fit.get("scopeReductionPct"):
            parts.append(f"{_n(budget_fit.get('scopeReductionPct'))}% scope cut needed")
        if budget_fit.get("gapAmount"):
            parts.append(f"{_inr(budget_fit.get('gapAmount'))} over")
        rows.append(("Budget fit", f"{status} - {'; '.join(parts)}" if parts else status))
    if schedule_fit:
        parts = []
        if schedule_fit.get("plannedWeeks"):
            parts.append(f"{_n(schedule_fit.get('requiredWeeklyHours', 0))} h/wk needed vs {_n(schedule_fit.get('availableWeeklyHours', 0))} h/wk available")
            parts.append(f"team {_n(schedule_fit.get('currentTeamSize', 1))} -> {_n(schedule_fit.get('suggestedTeamSize', 1))}")
        if schedule_fit.get("gapWeeks"):
            parts.append(f"{_n(schedule_fit.get('gapWeeks'))} weeks over")
        status = fit_labels.get(schedule_fit.get("status"), str(schedule_fit.get("status", "")))
        rows.append(("Schedule fit", f"{status} - {'; '.join(parts)}" if parts else status))
    widths = [56, 110]
    table = _table(document, ["Metric", "Estimate"], widths)
    for index, (label, value) in enumerate(rows):
        zebra = ZEBRA_FILL if index % 2 else None
        row = _add_row(table, ["", ""], widths, [zebra, zebra])
        _write(row.cells[0], label, size=8.5, bold=True)
        _write(row.cells[1], value, size=8.5)
    document.add_paragraph()

    components = fp.get("components") or []
    if components:
        document.add_heading("Function-point breakdown", level=2)
        widths = [18, 62, 24, 15, 47]
        table = _table(document, ["Type", "Component", "Complexity", "Weight", "Basis"], widths)
        for index, component in enumerate(components):
            zebra = ZEBRA_FILL if index % 2 else None
            row = _add_row(table, ["", "", "", "", ""], widths, [zebra] * 5)
            _write(row.cells[0], component.get("type", ""), size=8, bold=True)
            _write(row.cells[1], component.get("name", ""), size=8.5)
            _write(row.cells[2], str(component.get("complexity", "")).title(), size=8, color=MUTED)
            _write(row.cells[3], str(component.get("weight", "")), size=8, color=MUTED)
            _write(row.cells[4], component.get("basis", ""), size=8, color=MUTED)
        document.add_paragraph()

    drivers = fp.get("drivers") or []
    if drivers:
        document.add_heading("Top cost drivers", level=2)
        widths = [18, 78, 22, 48]
        table = _table(document, ["Type", "Component", "Weight", "Share of UFP"], widths)
        for index, driver in enumerate(drivers):
            zebra = ZEBRA_FILL if index % 2 else None
            row = _add_row(table, ["", "", "", ""], widths, [zebra] * 4)
            _write(row.cells[0], driver.get("type", ""), size=8, bold=True)
            _write(row.cells[1], driver.get("name", ""), size=8.5)
            _write(row.cells[2], str(driver.get("weight", "")), size=8, color=MUTED)
            _write(row.cells[3], f"{_n(driver.get('share', 0))}% of unadjusted FP", size=8, color=MUTED)
        document.add_paragraph()

    gsc = estimate.get("gsc") or []
    if gsc:
        document.add_heading("Value adjustment factors", level=2)
        widths = [70, 13, 70, 13]
        table = _table(document, ["Factor", "Rating", "Factor", "Rating"], widths)
        half = (len(gsc) + 1) // 2
        for index in range(half):
            left = gsc[index]
            right = gsc[index + half] if index + half < len(gsc) else None
            zebra = ZEBRA_FILL if index % 2 else None
            row = _add_row(table, ["", "", "", ""], widths, [zebra] * 4)
            _write(row.cells[0], left.get("factor", ""), size=8)
            _write(row.cells[1], f"{left.get('rating', 0)}/5", size=8, color=MUTED)
            if right:
                _write(row.cells[2], right.get("factor", ""), size=8)
                _write(row.cells[3], f"{right.get('rating', 0)}/5", size=8, color=MUTED)
        document.add_paragraph()

    if estimate.get("assumptions"):
        document.add_heading("Estimate assumptions", level=2)
        for assumption in estimate["assumptions"]:
            paragraph = document.add_paragraph(_clean(assumption), style="List Bullet")
            paragraph.paragraph_format.space_after = Pt(1)
    if estimate.get("exclusions"):
        document.add_heading("Estimate exclusions", level=2)
        for exclusion in estimate["exclusions"]:
            paragraph = document.add_paragraph(_clean(exclusion), style="List Bullet")
            paragraph.paragraph_format.space_after = Pt(1)


def _risk_management(document, management):
    heading = document.add_heading("Risk management (RMMM)", level=1)
    heading.paragraph_format.page_break_before = True
    document.add_paragraph(_clean(management.get("summary", "")))
    strategy = management.get("strategy") or {}
    for label, key in (("Mitigation", "mitigation"), ("Monitoring", "monitoring"), ("Management", "management")):
        paragraph = document.add_paragraph()
        paragraph.paragraph_format.space_after = Pt(3)
        run = paragraph.add_run(f"{label}: ")
        run.bold, run.font.size = True, Pt(9.5)
        body = paragraph.add_run(_clean(strategy.get(key, "")))
        body.font.size = Pt(9.5)
    if management.get("reviewCadence"):
        paragraph = document.add_paragraph()
        run = paragraph.add_run("Review cadence: ")
        run.bold, run.font.size = True, Pt(9)
        body = paragraph.add_run(_clean(management["reviewCadence"]))
        body.font.size = Pt(9)

    register = management.get("register") or []
    if register:
        document.add_heading("Risk register", level=2)
        widths = [12, 40, 15, 31, 32, 36]
        table = _table(document, ["Ref", "Risk", "P x I = Score", "Mitigation", "Monitoring", "Contingency"], widths)
        for index, risk in enumerate(register):
            zebra = ZEBRA_FILL if index % 2 else None
            row = _add_row(table, [""] * 6, widths, [zebra] * 6)
            _write(row.cells[0], risk.get("id", ""), size=7.5, color=MUTED)
            detail = f"{risk.get('title', '')}. {risk.get('description', '')} Owner: {risk.get('owner', '')}; status: {risk.get('status', 'Open')}."
            _write(row.cells[1], detail, size=7.5)
            _write(row.cells[2], f"{risk.get('probability', 0)} x {risk.get('impact', 0)} = {risk.get('score', 0)} ({str(risk.get('level', '')).title()})", size=7.5, color=MUTED)
            _write(row.cells[3], risk.get("mitigation", ""), size=7.5)
            monitoring = risk.get("monitoring") or {}
            monitor_text = f"{monitoring.get('metric', '')}; {monitoring.get('cadence', '')}; threshold: {monitoring.get('threshold', '')}"
            _write(row.cells[4], monitor_text, size=7.5, color=MUTED)
            _write(row.cells[5], risk.get("contingency", ""), size=7.5)
        document.add_paragraph()

    if management.get("assumptions"):
        document.add_heading("RMMM assumptions", level=2)
        for assumption in management["assumptions"]:
            paragraph = document.add_paragraph(_clean(assumption), style="List Bullet")
            paragraph.paragraph_format.space_after = Pt(1)


def build_docx(srs):
    document = Document()
    page = document.sections[0]
    page.page_width, page.page_height = Mm(210), Mm(297)
    page.left_margin = page.right_margin = Mm(22)
    page.top_margin = page.bottom_margin = Mm(20)
    page.different_first_page_header_footer = True
    _style_document(document)

    meta = srs.get("meta") or {}
    readiness = srs.get("readiness") or {}
    sections = srs.get("sections", [])
    items = [item for section in sections for item in section.get("items", [])]
    sourced = sum(1 for item in items if item.get("source") in ("Original request", "Client answer"))
    pending = sum(1 for item in items if item.get("source") == "To be confirmed")

    _cover(document, srs, meta)
    document.add_page_break()

    document.add_heading("Document control", level=1)
    control = _table(document, ["Field", "Detail"], [46, 120])
    rows = [("Version", meta.get("version", "0.1")), ("Status", meta.get("status", "Draft")), ("Date", meta.get("date", "")),
            ("Category", str(meta.get("category", "project")).title()), ("Prepared by", "BriefReady")]
    if readiness:
        rows.append(("Estimation readiness", f"{readiness.get('score', 0)}% ({readiness.get('decidedHigh', 0)} of {readiness.get('totalHigh', 0)} essentials decided)"))
    for index, (label, value) in enumerate(rows):
        row = _add_row(control, [label, value], [46, 120], [HEADER_FILL if index % 2 else None, None])
        _write(row.cells[0], label, size=8.5, bold=True)
        _write(row.cells[1], value, size=9)

    document.add_heading("At a glance", level=1)
    summary = document.add_paragraph()
    for label, value in (("Sourced items: ", sourced), ("    To be confirmed: ", pending)):
        bold = summary.add_run(label)
        bold.bold, bold.font.size = True, Pt(9.5)
        plain = summary.add_run(str(value))
        plain.font.size = Pt(9.5)

    if readiness:
        line = document.add_paragraph()
        line.add_run("Estimation readiness: ").bold = True
        line.add_run(f"{readiness.get('score', 0)}% \u2014 {readiness.get('decidedHigh', 0)} of {readiness.get('totalHigh', 0)} essential decisions made.")
        for paragraph in line.runs:
            paragraph.font.size = Pt(9.5)

    if readiness.get("blockers"):
        label = document.add_paragraph()
        label.paragraph_format.space_before = Pt(6)
        run = label.add_run("Blocking decisions")
        run.bold, run.font.size = True, Pt(9.5)
        for blocker in readiness["blockers"]:
            bullet = document.add_paragraph(_clean(blocker), style="List Bullet")
            bullet.paragraph_format.space_after = Pt(1)

    note = document.add_paragraph()
    note.paragraph_format.space_before = Pt(8)
    run = note.add_run("How to read this: Your request = written in the original message. Your answer = given in the question step. To be confirmed = not yet decided, and never treated as fact.")
    run.italic, run.font.size, run.font.color.rgb = True, Pt(8), MUTED
    document.add_page_break()

    for section in sections:
        document.add_heading(_clean(section.get("heading", "")), level=1)
        for paragraph_text in section.get("paragraphs", []):
            if str(paragraph_text).strip():
                document.add_paragraph(_clean(paragraph_text))
        # Section 15 is repeated more readably under "Questions for the client".
        section_items = [] if str(section.get("id")) == "15" else section.get("items", [])
        if section_items:
            table = _table(document, ["Ref", "Requirement", "Source", "Priority", "Done when"], WIDTHS_MM)
            for index, item in enumerate(section_items):
                is_open = item.get("source") == "To be confirmed"
                zebra = ZEBRA_FILL if index % 2 else None
                fills = [zebra, zebra, OPEN_FILL if is_open else zebra, zebra, zebra]
                row = _add_row(table, [""] * 5, WIDTHS_MM, fills)
                _write(row.cells[0], item.get("id", ""), size=8, color=MUTED)
                _write(row.cells[1], item.get("text", ""), size=9)
                if item.get("evidence"):
                    note = row.cells[1].add_paragraph()
                    note.paragraph_format.space_after = Pt(0)
                    evidence = note.add_run(_clean(item["evidence"]))
                    evidence.italic, evidence.font.size, evidence.font.color.rgb = True, Pt(7.5), MUTED
                _write(row.cells[2], SOURCE_LABELS.get(item.get("source"), item.get("source", "")), size=8, color=MUTED)
                _write(row.cells[3], str(item.get("priority", "")).title(), size=8, color=MUTED)
                _write(row.cells[4], " ".join(_clean(c) for c in item.get("criteria", [])) or "-", size=8, color=MUTED)
            document.add_paragraph()

        if str(section.get("id")) == "12" and srs.get("timeline"):
            _timeline(document, srs["timeline"])

    if srs.get("estimate"):
        _estimate(document, srs["estimate"])
    if srs.get("riskManagement"):
        _risk_management(document, srs["riskManagement"])

    if srs.get("checklist"):
        document.add_heading("Deliverables checklist", level=1)
        for item in srs["checklist"]:
            paragraph = document.add_paragraph(("\u2611  " if item.get("done") else "\u2610  ") + _clean(item.get("text", "")))
            paragraph.paragraph_format.space_after = Pt(2)

    if srs.get("clientQuestions"):
        document.add_heading("Questions for the client", level=1)
        for question in srs["clientQuestions"]:
            document.add_paragraph(_clean(question), style="List Number")

    if meta.get("revisions"):
        document.add_heading("Revision history", level=1)
        widths = [20, 28, 118]
        table = _table(document, ["Version", "Date", "Note"], widths)
        for index, revision in enumerate(meta["revisions"]):
            zebra = ZEBRA_FILL if index % 2 else None
            row = _add_row(table, ["", "", ""], widths, [zebra, zebra, zebra])
            for column, key in enumerate(("version", "date", "note")):
                _write(row.cells[column], revision.get(key, ""), size=9, color=MUTED if column < 2 else INK)

    _footer(page)
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()
