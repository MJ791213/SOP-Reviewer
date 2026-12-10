# Expected findings on the fixtures

`make_fixture.py` builds four SOPs on a generic template (QSP-…) and two
work instructions on Pillar's template (WI-…) with defects planted on purpose,
a small controlled standards list, and a standards log in Pillar's layout. `selftest.py` asserts that the scripts still
surface every one. This file is the baseline a review of the fixtures should
reach. If a change to the skill loses one of these, the change is wrong.

Run the QSP fixtures with `--no-conventions --strict-template --today
2026-12-09` (they are on another company's template), and the WI fixtures with
`--today 2026-12-09` alone, so Pillar's conventions apply.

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

## WI-7.5.1-03 - REAGENT LABELLING.docx — correct, on Pillar's template

No FAIL and no REVIEW. The header title is a `DOCPROPERTY ##TITLE##` field in a
locked content control; the footer sits in a content control and reads
"Distributed Electronically / Hardcopy is Uncontrolled … Doc. Template
Form-0001 Rev. 10"; there is no title on page 1 and no effective date. The
revision history dates are written three ways (`2023-05-02`, `03 MAR 2024`,
`16Aug2024`): all are read, and REV-5 passes with a recommendation to use one
format. HDR-7, FN-3, FTR-4, REV-8 and REV-10 are N/A.

Verdict: **Ready to publish.**

## WI-7.5.1-04 - EQUIPMENT CLEANING AND MAINTENANCE.docx — Pillar template, defects

| Check | Result | What was planted |
|---|---|---|
| HDR-3 | FAIL | The header field still shows "EQUIPMENT CLEANING"; the eQMS title property says "EQUIPMENT CLEANING AND MAINTENANCE" |
| FN-2 | FAIL | The file name follows the new title, the header the old one |
| FTR-3 | FAIL | Footer says Form-0001 Rev. 9; the current template is Rev. 10 |
| REV-9 | FAIL | The latest entry cites §5.4 for a title that is §5.3. Step §5.2.4 and a removal from §5.6 are left for the reviewer |
| HDR-8 | REVIEW | The file carries the eQMS properties of Rev 3; the header says Rev. 6 |
| FTR-2 | REVIEW | "Uncontrolled when printed": not the template's words |
| REV-5 | REVIEW | Rev 3 is dated before Rev 2: an earlier entry, so a correction to propose |
| REV-11 | REVIEW | Rev 3 is dated a year before Qualtrax published it |

Verdict: **Not ready.**

## standards-log.xlsx — a log in Pillar's layout

Ten rows under `Line ID | Body | Number | Description | Revision | Category |
Notes`, behind a cover sheet. Read correctly: ISO 14971 has an active row
(2019, A11:2021) and a legacy row (2007); CLSI EP05 is a 4th edition; 21 CFR
820 has no edition; the FDA guidance row is kept by title; "Lagacy" still
means legacy. An SOP citing ISO 14971:2007, CLSI EP05-A3 and ISO/TR 14969 gets
EDITION DIFFERS for each; 21 CFR 803 and IEC 62366-1 are NOT ON LIST.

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
