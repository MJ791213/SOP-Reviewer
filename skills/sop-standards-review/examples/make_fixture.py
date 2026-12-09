#!/usr/bin/env python3
"""Build a fixture SOP with planted defects, for the self-test.

    python3 make_fixture.py --out <dir>

Writes QSP-0042_Risk_Management_Rev3.docx: a plausible risk management SOP
carrying the defects listed in PLANTED below, one per kind of finding the
review is supposed to make. The planted list is the self-test's baseline, so
changing the fixture means changing selftest.py with it.
"""
import argparse
import os

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt

PLANTED = [
    "14971-7.2  no verification of the EFFECTIVENESS of risk controls, only implementation",
    "14971-8    no evaluation of overall residual risk, and no method or criteria for it",
    "14971-10   no production and post-production information collection or review",
    "14971-4.4  no criteria for risk acceptability when probability cannot be estimated",
    "14971-7.1  no risk control option hierarchy (inherently safe design first)",
    "sop-no-weakening  'a risk management plan may be prepared at the discretion of'",
    "sop-normative     mandatory hazard identification written as 'should'",
    "sop-criteria      'reviewed periodically' with no interval",
    "sop-internal      approver conflict: section 4 says RA Director, section 5.2 says QA Manager",
    "sop-placeholder   retention period left as TBD",
    "citation          ISO 14971:2007 (superseded by :2019)",
    "citation          ISO 13485:2003 (superseded by :2016)",
    "citation          21 CFR Part 820 called the 'Quality System Regulation (QSR)'",
]

SECTIONS = [
    ("1.0", "Purpose", [
        "This procedure defines the process for applying risk management to in vitro "
        "diagnostic medical devices designed and manufactured by the company.",
    ]),
    ("2.0", "Scope", [
        "This procedure applies to all IVD products at all stages of the product life "
        "cycle, from design and development through to commercial distribution.",
        "This procedure does not apply to occupational health and safety risks or to "
        "business risks.",
    ]),
    ("3.0", "Definitions", [
        "Harm: physical injury or damage to the health of people, or damage to property "
        "or the environment.",
        "Hazard: potential source of harm.",
        "Risk: combination of the probability of occurrence of harm and the severity of "
        "that harm.",
        "Residual risk: risk remaining after risk control measures have been implemented.",
    ]),
    ("4.0", "Responsibilities", [
        "The Regulatory Affairs Director shall approve the risk analysis and the risk "
        "management report for each product.",
        "The Project Manager shall maintain the risk management file for the duration of "
        "the project.",
        "The Quality Assurance Manager shall ensure that personnel performing risk "
        "management activities are trained on this procedure.",
    ]),
    ("5.0", "Procedure", []),
    ("5.1", "Risk Management Planning", [
        "A risk management plan may be prepared at the discretion of the Project Manager "
        "for each new product development project.",
        "Where a plan is prepared, it shall define the scope of the risk management "
        "activities, the responsibilities of the project team, and the criteria for risk "
        "acceptability expressed as the risk acceptability matrix in Attachment 1.",
    ]),
    ("5.2", "Risk Analysis", [
        "The intended use of the device shall be documented before the risk analysis "
        "begins.",
        "Hazards should be identified for normal and fault conditions using the hazard "
        "prompt list in Attachment 2.",
        "For each hazardous situation, the severity of harm and the probability of "
        "occurrence of harm shall be estimated using the scales in Attachment 1.",
        "The completed risk analysis shall be approved by the Quality Assurance Manager.",
    ]),
    ("5.3", "Risk Evaluation", [
        "Each estimated risk shall be compared against the risk acceptability matrix in "
        "Attachment 1 to determine whether risk reduction is required.",
    ]),
    ("5.4", "Risk Control", [
        "Where risk reduction is required, the project team shall select and implement "
        "risk control measures.",
        "The implementation of each risk control measure shall be verified and the "
        "verification recorded in the risk management file.",
        "Risks shall be reviewed periodically by the project team.",
    ]),
    ("5.5", "Residual Risk", [
        "After the risk control measures have been implemented, the residual risk for "
        "each hazardous situation shall be evaluated against the risk acceptability "
        "matrix in Attachment 1.",
        "Where a residual risk is not acceptable, further risk control measures shall be "
        "applied.",
    ]),
    ("5.6", "Risk Management Report", [
        "The Project Manager shall prepare a risk management report before the product is "
        "released for commercial distribution.",
        "The report shall summarise the risk management activities performed and the "
        "conclusions reached.",
    ]),
    ("6.0", "Records", [
        "The following records are generated by this procedure: risk management plan, "
        "risk analysis (FRM-0101), risk management report (FRM-0102).",
        "Records shall be retained in accordance with QSP-0004 Control of Records for a "
        "period of TBD years.",
    ]),
    ("7.0", "References", [
        "ISO 14971:2007 Medical devices - Application of risk management to medical devices",
        "ISO 13485:2003 Medical devices - Quality management systems",
        "21 CFR Part 820 Quality System Regulation (QSR)",
        "QSP-0004 Control of Records",
        "QSP-0011 Design and Development Control",
    ]),
    ("8.0", "Revision History", []),
]

REVISION_HISTORY = [
    ["Rev", "Date", "Author", "Description of Change", "DCR"],
    ["1", "2019-03-14", "A. Patel", "Initial release.", "DCR-000112"],
    ["2", "2022-07-01", "L. Nguyen", "Added the risk acceptability matrix in Attachment 1.",
     "DCR-000418"],
    ["3", "2025-11-20", "L. Nguyen",
     "Updated section 5.4 to require verification of risk control implementation.",
     "DCR-000562"],
]


def build(dest):
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(10)

    # Page header: document id, title, revision - the usual three-cell table.
    header = doc.sections[0].header
    table = header.add_table(rows=1, cols=3, width=doc.sections[0].page_width)
    cells = table.rows[0].cells
    cells[0].text = "QSP-0042"
    cells[1].text = "Risk Management Procedure"
    cells[2].text = "Rev. 3"

    footer = doc.sections[0].footer
    footer.paragraphs[0].text = ("Controlled document - printed copies are uncontrolled. "
                                 "Effective date: 2025-12-01")

    title = doc.add_paragraph("Risk Management Procedure")
    title.style = doc.styles["Title"]
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    for number, heading, paragraphs in SECTIONS:
        h = doc.add_paragraph("%s %s" % (number, heading))
        h.style = doc.styles["Heading 1" if number.endswith(".0") else "Heading 2"]
        for p in paragraphs:
            doc.add_paragraph(p)

    t = doc.add_table(rows=0, cols=5)
    t.style = "Table Grid"
    for row in REVISION_HISTORY:
        cells = t.add_row().cells
        for i, value in enumerate(row):
            cells[i].text = value

    doc.save(dest)
    return dest


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    dest = build(os.path.join(args.out, "QSP-0042_Risk_Management_Rev3.docx"))
    print("wrote %s" % dest)
    print("planted defects:")
    for p in PLANTED:
        print("  - %s" % p)


if __name__ == "__main__":
    main()
