#!/usr/bin/env python3
"""Build the fixture SOPs for the QA review self-test.

    python3 make_fixture.py --out <dir>

  QSP-0043_Training_Rev4.docx
      Every file name / header / footer / revision history defect in
      CONTROL_PLANTED. Judged with --today 2026-12-09.
  QSP-0044 Internal Audit Procedure Rev 2.docx
      Correct document control, written the awkward way real templates write
      it: a bare revision cell beside a page-number field, PAGE / NUMPAGES
      fields, a template id in the footer. Nothing may FAIL.
  QSP-0045 Complaint Handling Procedure Rev 2.docx  /  ... Rev 3.docx
      Two revisions of one SOP. Rev 3 carries the defects in REVISION_PLANTED:
      a change that was made and not entered in the revision history, an entry
      for a change that was not made, sections that contradict each other, and
      citation defects.
  WI-7.5.1-03 - REAGENT LABELLING.docx
      Correct document control on Pillar's template (Doc. Template Form-0001
      Rev. 10): the header title is a DOCPROPERTY field inside a locked content
      control, the footer sits in a content control, the eQMS properties are
      stored in the file, and there is no title on page 1. Nothing may FAIL.
  WI-7.5.1-04 - EQUIPMENT CLEANING AND MAINTENANCE.docx
      The same template with the defects in PILLAR_PLANTED.
  controlled-standards-list.csv
      A small standards list in the shape a company keeps one, to test the
      citation check against a controlled list.
  standards-log.xlsx
      A standards log laid out the way Pillar's is: body and number in separate
      columns, a free-text revision column, legacy rows marked in the notes.

The planted lists are the self-test's baseline: change a fixture and
selftest.py changes with it.
"""
import argparse
import os

from docx import Document
from docx.shared import Pt

# --------------------------------------------------------------------------
# Document-control fixtures: the header, footer and revision history checks.
# --------------------------------------------------------------------------

#: QSP-0043: every check in doc_control.py that can fail, fails once. Judged
#: with --today 2026-12-09 so the "dated in the future" check is stable.
CONTROL_PLANTED = [
    "FN-2    file name title 'Training' is a shortened form of the header title",
    "HDR-2   first-page header carries QSP-0034, default header QSP-0043",
    "HDR-3   first-page header title differs from the default header title",
    "HDR-3b  Word title property is stale ('Old Training SOP')",
    "HDR-5   header Rev. 4, latest revision history entry Rev 3",
    "HDR-6   'Page 1 of 3' typed into the footer instead of PAGE/NUMPAGES fields",
    "FTR-2   no controlled-copy statement (REVIEW: template-dependent)",
    "FTR-3   no template id (REVIEW: template-dependent)",
    "FTR-4   footer says Rev. 3, header Rev. 4",
    "REV-3   entries in the order 1, 3, 2",
    "REV-5   Rev 2 dated before Rev 1; Rev 3 dated after today; Rev 2 date ambiguous",
    "REV-7   Rev 2 description is just 'Updated.'",
    "REV-8   latest entry has no change-order reference",
    "REV-9   latest entry cites section 7.3, which does not exist",
    "REV-10  effective date 2026-01-15 is before the latest entry's date",
]

CONTROL_HISTORY = [
    ["Revision", "Effective Date", "Description of Change", "Author", "DCR No."],
    ["1", "2022-01-10", "Initial release.", "A. Patel", "DCR-000100"],
    ["3", "2027-02-01", "Revised section 7.3 retraining interval.", "L. Nguyen", ""],
    ["2", "03/04/2021", "Updated.", "L. Nguyen", "DCR-000200"],
]


def _three_cell_header(doc, part, values):
    table = part.add_table(rows=1, cols=len(values), width=doc.sections[0].page_width)
    for cell, value in zip(table.rows[0].cells, values):
        cell.text = value
    return table


def _body(doc, title, sections, history):
    t = doc.add_paragraph(title)
    t.style = doc.styles["Title"]
    for number, heading, paragraphs in sections:
        h = doc.add_paragraph("%s %s" % (number, heading))
        h.style = doc.styles["Heading 1"]
        for p in paragraphs:
            doc.add_paragraph(p)
    tbl = doc.add_table(rows=0, cols=len(history[0]))
    tbl.style = "Table Grid"
    for row in history:
        cells = tbl.add_row().cells
        for i, value in enumerate(row):
            cells[i].text = value


CONTROL_SECTIONS = [
    ("1.0", "Purpose", ["This procedure defines how personnel are trained and how "
                        "their competence is evaluated and recorded."]),
    ("2.0", "Scope", ["It applies to all personnel whose work affects product quality."]),
    ("3.0", "Procedure", ["Managers shall identify the training needs of each role. "
                          "Training effectiveness shall be evaluated within 90 days."]),
    ("4.0", "Revision History", []),
]


def build_control_defects(dest):
    doc = Document()
    doc.core_properties.title = "Old Training SOP"
    sec = doc.sections[0]
    sec.different_first_page_header_footer = True
    _three_cell_header(doc, sec.header, ["QSP-0043", "Training Procedure", "Rev. 4"])
    _three_cell_header(doc, sec.first_page_header,
                       ["QSP-0034", "Equipment Calibration Procedure", "Rev. 4"])
    for part in (sec.footer, sec.first_page_footer):
        part.paragraphs[0].text = "QSP-0043 Rev. 3    Effective date: 2026-01-15    Page 1 of 3"
    _body(doc, "Training Procedure", CONTROL_SECTIONS, CONTROL_HISTORY)
    doc.save(dest)
    return dest


def _field(paragraph, instr, shown):
    """Append a simple Word field (PAGE, NUMPAGES) showing `shown`."""
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), instr)
    r = OxmlElement("w:r")
    t = OxmlElement("w:t")
    t.text = shown
    r.append(t)
    fld.append(r)
    paragraph._p.append(fld)


def _complex_field(paragraph, instr, shown):
    """A field written as begin / instrText / separate / result / end runs.

    Unlike fldSimple, its displayed result is an ordinary run, so the cell's
    text reads "1" - exactly what a checker can mistake for a revision.
    """
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    def run_with(child):
        r = OxmlElement("w:r")
        r.append(child)
        paragraph._p.append(r)

    def fld_char(kind):
        e = OxmlElement("w:fldChar")
        e.set(qn("w:fldCharType"), kind)
        return e

    run_with(fld_char("begin"))
    it = OxmlElement("w:instrText")
    it.set(qn("xml:space"), "preserve")
    it.text = " %s " % instr
    run_with(it)
    run_with(fld_char("separate"))
    paragraph.add_run(shown)
    run_with(fld_char("end"))


def build_control_clean(dest):
    """QSP-0044: correct document control, written the way real templates are.

    The revision sits in a header cell as a bare "2" with no 'Rev' label, next
    to a cell holding only a PAGE field that shows "1" - which is a revision in
    the history too, so a checker that does not exclude page-field cells reads
    the wrong one. Page numbering is PAGE/NUMPAGES fields; the footer carries a
    controlled-copy statement and a template id.
    """
    doc = Document()
    sec = doc.sections[0]
    table = sec.header.add_table(rows=1, cols=4, width=sec.page_width)
    cells = table.rows[0].cells
    cells[0].text = "QSP-0044"
    cells[1].text = "Internal Audit Procedure"
    _complex_field(cells[2].paragraphs[0], "PAGE", "1")
    cells[3].text = "2"
    p = sec.footer.paragraphs[0]
    p.text = "Uncontrolled when printed. Template FRM-0001 Rev 5. Page "
    _field(p, "PAGE", "1")
    p.add_run(" of ")
    _field(p, "NUMPAGES", "1")
    sections = [
        ("1.0", "Purpose", ["This procedure defines how internal audits are planned and "
                            "conducted."]),
        ("2.0", "Scope", ["It applies to every process of the quality management system."]),
        ("3.0", "Audit Programme", ["The audit programme shall be approved annually."]),
        ("4.0", "Revision History", []),
    ]
    history = [
        ["Rev", "Date", "Description of Change", "Author", "Change Order"],
        ["1", "12-Mar-2023", "Initial release.", "A. Patel", "CO-0101"],
        ["2", "2025-06-30", "Section 3.0: audit programme approved annually, not "
                            "quarterly.", "L. Nguyen", "CO-0188"],
    ]
    _body(doc, "Internal Audit Procedure", sections, history)
    doc.save(dest)
    return dest


# --------------------------------------------------------------------------
# QSP-0045: two revisions, for the revision history and consistency checks.
# --------------------------------------------------------------------------

REVISION_PLANTED = [
    "claimed and done       5.1: logged within 1 working day (was 2)",
    "done, not claimed      5.3: investigation limit 30 -> 45 calendar days",
    "done, not claimed      5.5: closure approver QA Manager -> Regulatory Affairs Director",
    "claimed, not done      'Added section 5.6 Trending' - there is no section 5.6",
    "contradiction          5.5 Regulatory Affairs Director approves closure; 4.0 says QA Manager",
    "contradiction          6.0 records retained 10 years; 5.5 closed complaint records 7 years",
    "broken reference       5.2 'see Section 5.7' - there is no section 5.7",
    "not listed             FRM-0210 used in 5.1, absent from 7.0 References",
    "never used             'Adverse event' defined in 3.0 and used nowhere",
    "two editions           ISO 13485:2016 in 7.0, ISO 13485:2003 in 5.2",
    "retired wording        '21 CFR Part 820 Quality System Regulation' in 7.0",
]

_COMPLAINT_COMMON = {
    "purpose": ["This procedure defines how complaints about in vitro diagnostic products are "
                "received, evaluated, investigated and closed."],
    "scope": ["It applies to every complaint received for a released product, from any source."],
    "definitions": [
        "Complaint: any written, electronic or oral communication that alleges deficiencies "
        "related to the identity, quality, durability, reliability, usability, safety or "
        "performance of a device.",
        "Adverse event: an event associated with the use of a device that led or might have "
        "led to death or serious deterioration in health.",
    ],
    "responsibilities": [
        "The Quality Assurance Manager shall approve the closure of each complaint.",
        "The Regulatory Affairs Specialist shall assess each complaint for reportability.",
    ],
}


def _complaint_sections(rev):
    new = rev == 3
    return [
        ("1.0", "Purpose", _COMPLAINT_COMMON["purpose"]),
        ("2.0", "Scope", _COMPLAINT_COMMON["scope"]),
        ("3.0", "Definitions", _COMPLAINT_COMMON["definitions"]),
        ("4.0", "Responsibilities", _COMPLAINT_COMMON["responsibilities"]),
        ("5.0", "Procedure", []),
        ("5.1", "Receipt", [
            "Complaints shall be logged in the complaint log (FRM-0210) within %s of receipt."
            % ("1 working day" if new else "2 working days"),
        ]),
        ("5.2", "Evaluation", [
            "Each complaint shall be evaluated to determine whether an investigation is "
            "required%s." % (", as required by ISO 13485:2003 clause 8.2.2" if new else ""),
            "Where no investigation is performed, the reason shall be recorded%s."
            % (" (see Section 5.7)" if new else ""),
        ]),
        ("5.3", "Investigation", [
            "Investigations shall be completed within %s calendar days of receipt."
            % ("45" if new else "30"),
        ]),
        ("5.4", "Reportability", [
            "Each complaint shall be assessed for reportability under 21 CFR Part 803 in "
            "accordance with QSP-0050.",
        ]),
        ("5.5", "Closure", (
            ["The Regulatory Affairs Director shall approve the closure of each complaint.",
             "Closed complaint records shall be retained for 7 years."] if new else
            ["The Quality Assurance Manager shall approve the closure of each complaint."])),
        ("6.0", "Records", [
            "Complaint records shall be retained for 10 years in accordance with QSP-0004.",
        ]),
        ("7.0", "References", [
            "ISO 13485:2016 Medical devices - Quality management systems",
            "21 CFR Part 820 Quality System Regulation" if new else
            "21 CFR Part 820 Quality Management System Regulation",
            "21 CFR Part 803 Medical Device Reporting",
            "QSP-0050 Medical Device Reporting",
            "QSP-0004 Control of Records",
        ]),
        ("8.0", "Revision History", []),
    ]


def _complaint_history(rev):
    rows = [
        ["Rev", "Date", "Description of Change", "Author", "DCR"],
        ["1", "2021-05-03", "Initial release.", "A. Patel", "DCR-000310"],
        ["2", "2023-09-18", "Added section 5.4 Reportability.", "L. Nguyen", "DCR-000522"],
    ]
    if rev == 3:
        rows.append(["3", "2026-11-02",
                     "Section 5.1: complaints logged within 1 working day. "
                     "Added section 5.6 Trending.", "L. Nguyen", "DCR-000777"])
    return rows


def build_complaint(dest, rev):
    doc = Document()
    sec = doc.sections[0]
    _three_cell_header(doc, sec.header,
                       ["QSP-0045", "Complaint Handling Procedure", "Rev. %d" % rev])
    p = sec.footer.paragraphs[0]
    p.text = "Uncontrolled when printed. Template FRM-0001 Rev 5. Page "
    _field(p, "PAGE", "1")
    p.add_run(" of ")
    _field(p, "NUMPAGES", "1")
    t = doc.add_paragraph("Complaint Handling Procedure")
    t.style = doc.styles["Title"]
    for number, heading, paragraphs in _complaint_sections(rev):
        h = doc.add_paragraph("%s %s" % (number, heading))
        h.style = doc.styles["Heading 1" if number.endswith(".0") else "Heading 2"]
        for para in paragraphs:
            doc.add_paragraph(para)
    tbl = doc.add_table(rows=0, cols=5)
    tbl.style = "Table Grid"
    for row in _complaint_history(rev):
        cells = tbl.add_row().cells
        for i, value in enumerate(row):
            cells[i].text = value
    doc.save(dest)
    return dest


# --------------------------------------------------------------------------
# Pillar's template: content controls, an eQMS title field, stored properties.
# --------------------------------------------------------------------------

PILLAR_PLANTED = [
    "HDR-3   header title field is stale: it shows the old title, the eQMS "
    "##TITLE## property the new one",
    "FN-2    file name follows the new title, the header the old one",
    "HDR-8   eQMS properties are those of Rev 3, the header says Rev 6 (REVIEW)",
    "FTR-2   footer statement retyped, not the template's words (REVIEW)",
    "FTR-3   footer says Form-0001 Rev. 9, the current template is Rev. 10",
    "REV-5   Rev 3 dated before Rev 2: an earlier entry, so REVIEW not FAIL",
    "REV-11  Rev 3 dated a year before the eQMS published it (REVIEW)",
    "REV-9   latest entry cites section 5.4 for a title that is section 5.3; "
    "step 5.2.4 and a removal from section 5.6 are left to the reviewer",
]


def _sdt_wrap(element, alias):
    """Put a block element inside a locked content control, as the template does."""
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    sdt = OxmlElement("w:sdt")
    pr = OxmlElement("w:sdtPr")
    a = OxmlElement("w:alias")
    a.set(qn("w:val"), alias)
    lock = OxmlElement("w:lock")
    lock.set(qn("w:val"), "sdtContentLocked")
    pr.append(a)
    pr.append(lock)
    content = OxmlElement("w:sdtContent")
    sdt.append(pr)
    sdt.append(content)
    element.addprevious(sdt)
    content.append(element)
    return sdt


def _add_custom_properties(path, props):
    """Write docProps/custom.xml the way an eQMS stamps a file."""
    import shutil
    import zipfile
    from xml.sax.saxutils import escape
    items = "".join(
        '<property fmtid="{D5CDD505-2E9C-101B-9397-08002B2CF9AE}" pid="%d" name="%s">'
        "<vt:lpwstr>%s</vt:lpwstr></property>" % (i, escape(k, {'"': "&quot;"}), escape(v))
        for i, (k, v) in enumerate(props.items(), 2))
    custom = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
              '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/'
              'custom-properties" xmlns:vt="http://schemas.openxmlformats.org/officeDocument/'
              '2006/docPropsVTypes">%s</Properties>' % items)
    tmp = path + ".tmp"
    with zipfile.ZipFile(path) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == "[Content_Types].xml":
                data = data.replace(
                    b"</Types>",
                    b'<Override PartName="/docProps/custom.xml" ContentType="application/'
                    b'vnd.openxmlformats-officedocument.custom-properties+xml"/></Types>')
            elif item.filename == "_rels/.rels":
                data = data.replace(
                    b"</Relationships>",
                    b'<Relationship Id="rIdCustom" Type="http://schemas.openxmlformats.org/'
                    b'officeDocument/2006/relationships/custom-properties" '
                    b'Target="docProps/custom.xml"/></Relationships>')
            zout.writestr(item, data)
        zout.writestr("docProps/custom.xml", custom)
    shutil.move(tmp, path)


def _pillar_doc(dest, header_title, rev, footer_cells, sections, history, props):
    doc = Document()
    sec = doc.sections[0]
    table = sec.header.add_table(rows=2, cols=2, width=sec.page_width)
    # Row 1: logo control (empty) | title drawn from the eQMS title property.
    _sdt_wrap(table.cell(0, 0).paragraphs[0]._p, "Logo")
    title_p = table.cell(0, 1).paragraphs[0]
    _complex_field(title_p, 'DOCPROPERTY "##TITLE##" \\* MERGEFORMAT', header_title)
    _sdt_wrap(title_p._p, "Doc Title")
    # Row 2: revision | page x of y.
    table.cell(1, 0).text = "Rev. %s" % rev
    page_p = table.cell(1, 1).paragraphs[0]
    page_p.add_run("Page ")
    _complex_field(page_p, "PAGE", "1")
    page_p.add_run(" of ")
    _complex_field(page_p, "NUMPAGES", "2")
    _sdt_wrap(page_p._p, "Page")
    ftable = sec.footer.add_table(rows=1, cols=len(footer_cells), width=sec.page_width)
    for cell, lines in zip(ftable.rows[0].cells, footer_cells):
        cell.text = lines[0]
        for line in lines[1:]:
            cell.add_paragraph(line)
    _sdt_wrap(ftable._tbl, "Footer")
    # No title on page 1: the header is where the template names the document.
    for number, heading, paragraphs in sections:
        h = doc.add_paragraph("%s %s" % (number, heading))
        h.style = doc.styles["Heading 1" if "." not in number else "Heading 2"]
        for para in paragraphs:
            doc.add_paragraph(para)
    tbl = doc.add_table(rows=0, cols=len(history[0]))
    tbl.style = "Table Grid"
    for row in history:
        cells = tbl.add_row().cells
        for i, value in enumerate(row):
            cells[i].text = value
    doc.save(dest)
    _add_custom_properties(dest, props)
    return dest


PILLAR_FOOTER = [["Distributed Electronically", "Hardcopy is Uncontrolled"],
                 ["PROPRIETARY AND CONFIDENTIAL"],
                 ["Doc. Template", "Form-0001", "Rev. 10"]]


def build_pillar_clean(dest):
    title = "WI-7.5.1-03 - REAGENT LABELLING"
    sections = [
        ("1", "PURPOSE AND SCOPE", ["This work instruction describes how reagent containers "
                                    "are labelled before release to inventory."]),
        ("2", "REFERENCES", ["FM-7.5.1-09 REAGENT LABEL LOG"]),
        ("3", "DEFINITIONS AND ACRONYMS", ["QC: Quality Control"]),
        ("4", "AUTHORITIES AND RESPONSIBILITIES", ["Manufacturing labels each container. "
                                                   "QC verifies the label."]),
        ("5", "PROCEDURE", []),
        ("5.1", "Printing the Label", ["Print the label from the approved label template."]),
        ("5.2", "Applying the Label", ["Apply the label and record it in FM-7.5.1-09."]),
        ("5.3", "Label Verification", ["QC shall verify each label against the batch "
                                       "record before release."]),
        ("6", "RECORDS", ["FM-7.5.1-09 REAGENT LABEL LOG"]),
        ("7", "REVISION HISTORY", []),
    ]
    history = [
        ["Rev", "Description", "Date", "Name"],
        ["1", "Initial release", "2023-05-02", "A. Reviewer"],
        ["2", "In §5.2, added the label log FM-7.5.1-09.", "03 MAR 2024", "A. Reviewer"],
        ["3", "In §4, added the QC responsibility.", "16Aug2024", "B. Author"],
        ["4", "Added §5.3 Label Verification.", "11Feb2025", "B. Author"],
    ]
    props = {"##TITLE##": title, "##NUMBER##": "WI-7.5.1-03", "##REVISION##": "3",
             "##STATUS##": "Published", "##DATE_PUBLISHED##": "8/20/2024 9:00:00 AM"}
    return _pillar_doc(dest, title, 4, PILLAR_FOOTER, sections, history, props)


def build_pillar_defects(dest):
    sections = [
        ("1", "PURPOSE AND SCOPE", ["This work instruction describes how production "
                                    "equipment is cleaned and maintained."]),
        ("2", "REFERENCES", ["FM-7.5.1-12 EQUIPMENT CLEANING LOG"]),
        ("3", "DEFINITIONS AND ACRONYMS", ["PM: Preventive Maintenance"]),
        ("4", "AUTHORITIES AND RESPONSIBILITIES", ["Manufacturing cleans the equipment."]),
        ("5", "PROCEDURE", []),
        ("5.1", "Daily Cleaning", ["Wipe down the work surfaces at the end of each shift."]),
        ("5.2", "Weekly Cleaning", ["Clean the instrument exterior.", "Empty the waste.",
                                    "Record the cleaning in FM-7.5.1-12."]),
        ("5.3", "Cleaning Log Review", ["QC shall review the cleaning log monthly."]),
        ("6", "RECORDS", ["FM-7.5.1-12 EQUIPMENT CLEANING LOG"]),
        ("7", "REVISION HISTORY", []),
    ]
    history = [
        ["Rev", "Description", "Date", "Name"],
        ["1", "Initial release", "2021-04-12", "A. Reviewer"],
        ["2", "In §5.1, added the end-of-shift wipe down.", "2022-12-02", "A. Reviewer"],
        ["3", "In §5.2, added the waste step.", "2022-01-06", "A. Reviewer"],
        ["4", "In §2, added FM-7.5.1-12.", "2023-09-18", "B. Author"],
        ["5", "In §4, updated Manufacturing.", "03 MAR 2024", "B. Author"],
        ["6", "Added §5.2.4. In §5.4, updated the title from Log Check to Cleaning Log "
              "Review. Updated the maintenance schedule and removed it from §5.6. In §1, "
              "added maintenance to the scope.", "11Feb2025", "B. Author"],
    ]
    props = {"##TITLE##": "WI-7.5.1-04 - EQUIPMENT CLEANING AND MAINTENANCE",
             "##NUMBER##": "WI-7.5.1-04", "##REVISION##": "3", "##STATUS##": "Published",
             "##DATE_PUBLISHED##": "1/6/2023 1:26:08 PM"}
    footer = [["Uncontrolled when printed"], ["PROPRIETARY AND CONFIDENTIAL"],
              ["Doc. Template", "Form-0001", "Rev. 9"]]
    # The header field still shows the title as it was before the eQMS title changed.
    return _pillar_doc(dest, "WI-7.5.1-04 - EQUIPMENT CLEANING", 6, footer, sections,
                       history, props)


#: A standards log in Pillar's layout: Line ID | Body | Number | Description |
#: Revision | Category | Notes, under a title row.
STANDARDS_LOG_ROWS = [
    ["STANDARDS LOG", None, None, None, None, None, None],
    ["Line ID", "Body", "Number", "Description", "Revision", "Category", "Notes"],
    [1, "ISO (EN)", "13485", "Medical devices - Quality management systems", "2016",
     "Quality System", "EN ISO 13485:2016+A11:2021"],
    [2, "ISO", "14971", "Application of risk management to medical devices",
     "2019; (EN: 2019+A11:2021)", "Risk Management", None],
    [3, "ISO", "14971", "Application of risk management to medical devices", "2007",
     "Risk Management", "Legacy"],
    [4, "ANSI/AAMI/ISO", "15223-1", "Symbols to be used with information supplied by the "
     "manufacturer", "2021; (EN) 2021+A1:2025", "Labeling", None],
    [5, "CLSI", "EP05", "Evaluation of Precision of Quantitative Measurement Procedures",
     "4th ed. 2025", "Performance", None],
    [6, "FDA", "21 CFR Part 820", "Quality Management System Regulation",
     "Current; effective 2026-02-02", "Regulation", None],
    [7, "FDA", "N/A", "Applying Human Factors and Usability Engineering to Medical Devices",
     "2026", "Guidance", None],
    [8, "EU", "2017/746", "In Vitro Diagnostic Medical Devices Regulation (IVDR)", "2017",
     "Regulation", "As amended by (EU) 2024/1860"],
    [9, "ISO/TR", "14969", "Guidance on the application of ISO 13485:2003", "2004",
     "Quality System", "Lagacy"],
    [10, "IEC", "62304", "Medical device software - Software life cycle processes",
     "2006+A1:2015", "Software", None],
]


def build_standards_log(dest):
    import openpyxl
    wb = openpyxl.Workbook()
    cover = wb.active
    cover.title = "Cover"
    cover.append(["FM-4.2.4-02 - STANDARDS LOG"])
    cover.append(["Rev", "Description", "Date"])
    cover.append([9, "Example cover sheet", "2026-09-21"])
    ws = wb.create_sheet("Standard")
    for row in STANDARDS_LOG_ROWS:
        ws.append(row)
    wb.save(dest)
    return dest


CONTROLLED_LIST_CSV = """Standard No.,Edition,Title,Status
ISO 13485,2016,Medical devices - Quality management systems,Active
ISO 14971,2019,Application of risk management to medical devices,Active
ISO 14971,2007,Application of risk management to medical devices,Withdrawn
ISO 15223-1:2021,,Symbols to be used with information supplied by the manufacturer,Active
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    j = lambda name: os.path.join(args.out, name)  # noqa: E731
    print("wrote %s" % build_control_defects(j("QSP-0043_Training_Rev4.docx")))
    print("wrote %s" % build_control_clean(j("QSP-0044 Internal Audit Procedure Rev 2.docx")))
    print("wrote %s" % build_complaint(j("QSP-0045 Complaint Handling Procedure Rev 2.docx"), 2))
    print("wrote %s" % build_complaint(j("QSP-0045 Complaint Handling Procedure Rev 3.docx"), 3))
    print("wrote %s" % build_pillar_clean(j("WI-7.5.1-03 - REAGENT LABELLING.docx")))
    print("wrote %s" % build_pillar_defects(
        j("WI-7.5.1-04 - EQUIPMENT CLEANING AND MAINTENANCE.docx")))
    print("wrote %s" % build_standards_log(j("standards-log.xlsx")))
    open(j("controlled-standards-list.csv"), "w").write(CONTROLLED_LIST_CSV)
    print("wrote %s" % j("controlled-standards-list.csv"))


if __name__ == "__main__":
    main()
