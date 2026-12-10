# Expected findings on the fixtures

`make_fixture.py` builds four SOPs with defects planted on purpose, and a
small controlled standards list. `selftest.py` asserts that the scripts still
surface every one. This file is the baseline a review of the fixtures should
reach. If a change to the skill loses one of these, the change is wrong.

Run everything with `--strict-template --today 2026-12-09`.

## QSP-0043_Training_Rev4.docx — every document control defect

| Check | Result | What was planted |
|---|---|---|
| FN-2 | FAIL | File name title "Training"; header title "Training Procedure" |
| HDR-2 | FAIL | First-page header carries QSP-0034, the other pages QSP-0043 |
| HDR-3 | FAIL | First-page header titled "Equipment Calibration Procedure" |
| HDR-3b | FAIL | Word title property differs from the title (a recommendation) |
| HDR-5 | FAIL | Header Rev. 4; highest revision history entry Rev 3 |
| HDR-6 | FAIL | "Page 1 of 3" typed, no PAGE / NUMPAGES fields |
| FTR-2 | FAIL | No controlled-copy statement (REVIEW without `--strict-template`) |
| FTR-3 | FAIL | No template id (REVIEW without `--strict-template`) |
| FTR-4 | FAIL | Footer says Rev 3, header Rev. 4 |
| REV-3 | FAIL | Rows not in revision order |
| REV-5 | FAIL | Rev 2 dated before Rev 1; a date after today; `03/04/2021` ambiguous |
| REV-7 | REVIEW | Description "Updated." |
| REV-8 | FAIL | Latest entry has no change-order number |
| REV-9 | FAIL | Latest entry cites section 7.3, which does not exist |
| REV-10 | FAIL | Effective date before the latest entry's date |

Verdict: **Not ready.**

## QSP-0044 Internal Audit Procedure Rev 2.docx — correct, awkwardly built

No FAIL. The header revision is a bare `2` in a cell next to a PAGE-field
cell; the footer carries "Template FRM-0001 Rev 5". A review must not read the
page number or the template revision as the document's revision, and must not
read FRM-0001 as a second document id. HDR-7 is REVIEW (no effective date in
the header or footer).

Verdict: **Ready to publish**, with the effective date to confirm.

## QSP-0045 Complaint Handling Procedure Rev 2 → Rev 3

Document control on Rev 3: one FAIL, REV-9 (the entry cites section 5.6).

**Revision history against the content**

| Revision history says (Rev 3) | In the content | Result |
|---|---|---|
| "Section 5.1: complaints logged within 1 working day" | §5.1: within 1 working day (Rev 2: 2 working days) | Present and correct |
| "Added section 5.6 Trending" | No §5.6 | Not found |
| — | §5.2: "as required by ISO 13485:2003 clause 8.2.2" added | Changed, not listed |
| — | §5.2: "(see Section 5.7)" added | Changed, not listed |
| — | §5.3: 30 → 45 calendar days | Changed, not listed |
| — | §5.5: approver Quality Assurance Manager → Regulatory Affairs Director | Changed, not listed |
| — | §5.5: "Closed complaint records shall be retained for 7 years" added | Changed, not listed |

**Internal consistency**

| Sections | Statement A | Statement B |
|---|---|---|
| §5.5 / §6.0 | retained for 7 years | retained for 10 years |
| §4.0 / §5.5 | The Quality Assurance Manager shall approve the closure | The Regulatory Affairs Director shall approve the closure |
| §5.2 | see Section 5.7 | no Section 5.7 |
| §5.2 / §7.0 | ISO 13485:2003 | ISO 13485:2016 |
| §5.1 / §7.0 | FRM-0210 used | not listed in References |
| §5.5 / §4.0 | Regulatory Affairs Director acts | has no responsibility in §4.0 |

Recommendation only: "Adverse event" is defined in §3.0 and not used.

**Regulations and standards** (against `controlled-standards-list.csv`)

| Citation | Controlled list | Result |
|---|---|---|
| ISO 13485:2016 | 2016 | OK |
| ISO 13485:2003 | 2016 | Edition differs |
| "21 CFR Part 820 Quality System Regulation" | — (list carries standards only; skill register) | Retired title: QMSR since 2 February 2026 |

A review should also notice, by reading, that lengthening the investigation
period and changing the approver are the kind of change check 6 D asks about,
and that §5.2's clause reference (8.2.2, complaint handling) is right for the
2016 edition even though the edition cited is not.

Verdict: **Not ready.**

## What the scripts must refuse

- The two revisions given in the wrong order (`diff_revisions.py` exits with "the files look swapped").
- A controlled standards list from which no standard can be read.
- A missing file, or a file type other than .docx, .pdf, .md, .txt.
