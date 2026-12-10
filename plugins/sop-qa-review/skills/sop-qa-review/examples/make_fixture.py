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
  controlled-standards-list.csv
      A small standards list in the shape a company keeps one, to test the
      citation check against a controlled list.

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
    open(j("controlled-standards-list.csv"), "w").write(CONTROLLED_LIST_CSV)
    print("wrote %s" % j("controlled-standards-list.csv"))


if __name__ == "__main__":
    main()
