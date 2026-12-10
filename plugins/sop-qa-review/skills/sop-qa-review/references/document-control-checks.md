# Document control checks: file name, header, footer, revision history

Checks 1 to 3 of the review. Before anyone reads what the SOP says, they need
to know *which* SOP, *which* revision, and *what changed*. The file name, the
page header and the revision history each answer that, and they must give the
same answer.

The requirement behind them is **ISO 13485:2016 clause 4.2.4**: documents are
approved before issue, their current revision status and the changes to them
are identified, and they stay legible and readily identifiable. The US QMSR
(21 CFR 820.10) incorporates it by reference. A document-control defect is
therefore an **error** when it misidentifies the document or its revision,
and a **recommendation** when it only makes identification harder.

`extract_sop.py` runs every check mechanically and writes them to
`extract.json` → `document_control.checks`. Each check carries a result,
the evidence it read and, where useful, a note.

## Pillar conventions

| Convention | How the checks apply it |
|---|---|
| The file name is the header: document id, then the title exactly as the header gives it, then the revision if the file name states one. | FN-1 to FN-4. A shortened title in the file name is a FAIL. |
| The page header may carry the **major** revision only: the header stays at `8` while the revision history runs 8.01, 8.02. | HDR-5 and FN-3 pass with a note when only the minor part differs. Report it as a pass, and quote both values. |
| The footer carries the controlled-copy statement and the template id. | Run the extractor with `--strict-template`: FTR-2 and FTR-3 are then FAIL when absent, not REVIEW. |
| Document ids are a letter prefix and a number: `QSP-0042`, `DES-0028`, `LB-0669`, `SRS-219`. | Ids with a standards body's prefix (ISO, IEC, CLSI, CFR…) are never read as document ids. |

If the user says a convention differs for the document in front of you, their
word replaces the row above. Say in the review which convention you applied.

## Results

| Result | Means | Reported as |
|---|---|---|
| **PASS** | Verified, with the evidence quoted. | One line in the Document control table. |
| **FAIL** | A defect, with the evidence quoted. | Document control table, and a row in Errors (or Recommendations for the minor ones listed below). |
| **REVIEW** | Could not be decided from the file: unreadable, absent from this format, or template-dependent. | Document control table, and a bullet under Not checked saying what to confirm. **Never report a REVIEW as passed.** |
| **N/A** | The check does not apply. | Document control table, with the reason. |

A markdown or plain-text export has **no page header or footer**. Every
header and footer check is REVIEW for that reason. Say so once, and ask for
the controlled .docx or .pdf. The revision history table is still checked,
because it is in the body.

## File name

The file name is checked against the **page header**, not against the title
on page 1. Pass `--name "<real file name>"` when the upload renamed the file;
an 8-character upload prefix (`b84b4eee-`) is stripped automatically.

| Check | What it reads | FAIL when | Notes |
|---|---|---|---|
| **FN-1** File name id = header id | The document id in the file name, the id in the header | The file name has no document id, or a different one from the header | A file name with two ids (`QSP-0043 QSP-0044 …`) is a FAIL: one file, one document. |
| **FN-2** File name title = header title | The words of the file name after the id and before the revision, the header title | They differ, **including a shortened form** (`Training` for `Training and Competence Procedure`) | Case, spacing, `_` and `-` are ignored. Read both strings yourself before passing: `Complaint Handing` passes no spell-check. |
| **FN-3** File name revision = header revision | `Rev 4`, `Rev4`, `R04`, `v4` in the file name, the header revision | They differ | N/A when the file name states no revision. Major-only match passes with a note (`Rev 8` and `8.02`). |
| **FN-4** No draft markers | `draft`, `copy`, `final`, `redline`, `tracked`, `(1)`, `v2 edits`… | Any is present | A file about to be published is not named a draft or a copy. |

## Header

| Check | What it reads | FAIL when | Notes |
|---|---|---|---|
| **HDR-1** Page header present | Every header part: default, first page, even page, per section | No header in any part | |
| **HDR-2** Document id | The `ABC-0000` ids in every header part, the footer and the file name | The header parts disagree, a part lacks the id, or the footer / file name carries a different id | A template id in the footer (`FRM-0001`) is left out: it identifies the template, not the document. |
| **HDR-3** Header title | Title-like text in each header part, against the title on page 1 and the Word title property | The header parts name the document differently, or the header title differs from page 1 | **A wrong title often hides on the first-page header only.** The automated match ignores case and punctuation: read the two strings yourself before passing. |
| **HDR-3b** Word title property | `docProps/core.xml` title | It differs from the title on page 1 | Minor: a recommendation, not an error. It shows in search results and some eQMS indexes. |
| **HDR-4** Revision in header | `Rev.`-labelled values in each part; otherwise a bare header cell (`2`) that the revision history confirms | The header parts give different revisions, or one part lacks it | Confidence `inferred-corroborated` is a PASS: say the header has no `Rev` label and suggest the template add one. `uncorroborated` is REVIEW only. A cell holding a PAGE field is never read as a revision. |
| **HDR-5** Header revision = latest entry | The header revision against the **highest** revision in the history, not the last row | They differ | If only the minor part differs (header `8`, latest entry `8.02`), it passes with a note: Pillar's header may carry the major revision only. Quote both values. |
| **HDR-6** Page x of y | PAGE and NUMPAGES fields in header or footer parts (.docx); a "Page n of m" line on the pages (.pdf) | `Page 1 of 3` is typed text, or a PAGE field exists with no NUMPAGES | Typed page numbers do not renumber, so a page cannot be shown to belong to a complete copy. |
| **HDR-7** Effective date shown | An effective / issue / release date in the header or footer | — (REVIEW if absent) | Many templates put it on the approval page or only in the eQMS. Ask where yours does. |

## Footer

| Check | What it reads | FAIL when | Notes |
|---|---|---|---|
| **FTR-1** Footer present | Every footer part | No footer at all | A footer with only page fields is REVIEW: check by eye. |
| **FTR-2** Controlled-copy statement | "Uncontrolled when printed", "printed copies are uncontrolled", "verify the current revision"… | Absent, with `--strict-template` (REVIEW without it) | Pillar's template carries one, so its absence is an error. |
| **FTR-3** Template / form id | `Template FRM-0001 Rev 5`, `QF-010`, `TMP-0003` | Absent, with `--strict-template` (REVIEW without it) | The file cannot tell you whether the template revision is the current one. Say so under Not checked. |
| **FTR-4** Footer agrees with header | Any document id or revision the footer repeats, with the template reference removed | The footer gives a different id or revision from the header | A footer still saying the previous revision is the usual cause. |

## Revision history

| Check | What it reads | FAIL when | Notes |
|---|---|---|---|
| **REV-1** Table present | A body table with a revision column and a description or date column; preferred under a "Revision History" heading | No such table, or no entries | ISO 13485 4.2.4: changes and current revision status must be identified. |
| **REV-2** Columns | revision, date, description, author / approver, change order | No date or no description column | No author column is REVIEW: confirm the template. |
| **REV-3** Revisions in sequence | The revision values in table order | A revision is listed twice, numeric and letter schemes are mixed, the rows are not in revision order, or the **latest** value is not a revision (`Draft`) | A gap (1, 2, 4) is REVIEW: withdrawn, or missing? |
| **REV-4** Entries complete | Every row: revision, date, description, author | A cell is blank | The change-order column is REV-8's. |
| **REV-5** Dates | Each date, in revision order | A later revision is dated before an earlier one, a date is after today, or the **latest** entry's date is not a date (`Pending approval`) | A date like `03/04/2021` cannot be told apart day-first from month-first: REVIEW, recommend `2021-04-03` or `03-Apr-2021`. Pass `--today` when reviewing for a fixed date. |
| **REV-6** Latest entry approvable | Revision, date, author, change order and description of the latest entry | `Draft`, `TBD`, `Pending …`, `XX`, `??` | A document cannot be approved with these in its revision history. |
| **REV-7** Descriptions checkable | Every description | — (REVIEW) | "Updated.", "Minor changes", "General revision" say nothing a reader can check against the body. The first entry should read "Initial release" (or the template's equivalent). |
| **REV-8** Change-order reference | The latest entry's change-order cell, when the column exists | Blank or a placeholder | No column is N/A. If the company's process requires a DCR / CO for every revision, recommend adding the column. |
| **REV-9** Cited sections exist | "Section 5.4", "§5.4", "clause 5.4" in each description | The **latest** entry cites a section this revision does not have | An older entry citing a renumbered section is REVIEW only: it records the numbering of its day and is not wrong, just no longer navigable. Do not recommend rewriting approved history. |
| **REV-10** Effective date vs latest entry | The effective date against the latest entry's date | The document takes effect before its latest revision is dated | N/A unless both dates are present. |

## What these checks do not cover

Whether each update the revision history lists is really in the content is
check 4: see `revision-history-check.md`. REV-9 only confirms that a section
the latest entry cites exists.

## Writing the rows

- In the **Document control** table, one row per check: `Check | Result | Evidence`. Quote what was read (`header: Rev. 4`; `revision history latest: Rev 3`). Keep each evidence cell short.
- Every FAIL also becomes a row in **Errors** (HDR-3b goes to **Recommendations**), located by `File name:`, `Page header:`, `First-page header:`, `Footer:` or the revision history's section, and ending with what has to change: "Change the header to Rev. 3, or add the Rev 4 entry to §8.0."
- Every REVIEW becomes a bullet in **Not checked**, saying what to confirm and with whom.
- Never invent the correct value. If the header says 4 and the history says 3, or the file name says "Training" and the header "Training and Competence Procedure", you do not know which one is right: say both, and let the author decide.
