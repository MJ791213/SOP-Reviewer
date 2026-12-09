# Document control checks: header, footer, revision history

The QA half of the review. Before anyone asks whether the SOP says what the
standards require, they need to know *which* SOP, *which* revision, and
*what changed*. These checks answer that.

The requirement behind them is **ISO 13485:2016 clause 4.2.4**: documents are
approved before issue, their current revision status and the changes to them
are identified, and they stay legible and readily identifiable. The US QMSR
(21 CFR 820.10) incorporates it by reference. A document-control defect is
therefore an **error** when it misidentifies the document or its revision,
and a **recommendation** when it only makes identification harder.

`extract_sop.py` runs every check mechanically and writes them to
`extract.json` → `document_control.checks`. Each check carries a result,
the evidence it read and, where useful, a note.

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

## Header

| Check | What it reads | FAIL when | Notes |
|---|---|---|---|
| **HDR-1** Page header present | Every header part: default, first page, even page, per section | No header in any part | |
| **HDR-2** Document id | The `ABC-0000` ids in every header part, the footer and the file name | The header parts disagree, a part lacks the id, or the footer / file name carries a different id | A template id in the footer (`FRM-0001`) is left out: it identifies the template, not the document. |
| **HDR-3** Header title | Title-like text in each header part, against the title on page 1 and the Word title property | The header parts name the document differently, or the header title differs from page 1 | **A wrong title often hides on the first-page header only.** The automated match ignores case and punctuation: read the two strings yourself before passing. |
| **HDR-3b** Word title property | `docProps/core.xml` title | It differs from the title on page 1 | Minor: a recommendation, not an error. It shows in search results and some eQMS indexes. |
| **HDR-4** Revision in header | `Rev.`-labelled values in each part; otherwise a bare header cell (`2`) that the revision history confirms | The header parts give different revisions, or one part lacks it | Confidence `inferred-corroborated` is a PASS: say the header has no `Rev` label and suggest the template add one. `uncorroborated` is REVIEW only. A cell holding a PAGE field is never read as a revision. |
| **HDR-5** Header revision = latest entry | The header revision against the **highest** revision in the history, not the last row | They differ | If only the minor part differs (header `8`, latest entry `8.02`), it passes with a note: some companies put only the major revision in the header. Confirm the convention rather than raising it. |
| **HDR-6** Page x of y | PAGE and NUMPAGES fields in header or footer parts (.docx); a "Page n of m" line on the pages (.pdf) | `Page 1 of 3` is typed text, or a PAGE field exists with no NUMPAGES | Typed page numbers do not renumber, so a page cannot be shown to belong to a complete copy. |
| **HDR-7** Effective date shown | An effective / issue / release date in the header or footer | — (REVIEW if absent) | Many templates put it on the approval page or only in the eQMS. Ask where yours does. |

## Footer

| Check | What it reads | FAIL when | Notes |
|---|---|---|---|
| **FTR-1** Footer present | Every footer part | No footer at all | A footer with only page fields is REVIEW: check by eye. |
| **FTR-2** Controlled-copy statement | "Uncontrolled when printed", "printed copies are uncontrolled", "verify the current revision"… | — (REVIEW if absent) | Template-dependent, so never a FAIL by itself. If the company template requires one, its absence is an error. |
| **FTR-3** Template / form id | `Template FRM-0001 Rev 5`, `QF-010`, `TMP-0003` | — (REVIEW if absent) | The file cannot tell you whether the template revision is current. Say so. |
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

## The one check the script cannot do: is each change in the body?

`document_control.latest_entry_claims` splits the latest entry's description
into its claims, with any section each one cites and whether that section
exists. **For every claim, find it in the body and say what you found.**

- "Updated §5.4 to require verification of risk control implementation" means §5.4 must now say so.
- "Added section 9 Environmental Monitoring" means §9 must exist and be about that.
- "Administrative changes only" means there must be no change in a requirement, value, responsibility or record. If there is one, that is an error: the history misrepresents the revision.

A claim you cannot place in a readable document is an **error**: "claimed but
not found". Older entries describe changes already built in: check them only
if one looks contradicted by the current text.

When the **previous revision** is supplied as well, check the other direction
too: every substantive difference between the two revisions must be described
by the latest entry. A changed requirement, limit, interval, responsibility or
record with no entry is an error. Formatting, pagination and the revision
history table itself need no entry. For a full mechanical comparison and an
annotated copy of the document, use `doc-revision-review`.

## Writing the rows

- In the **Document control** table, one row per check: `Check | Result | Evidence`. Quote what was read (`header: Rev. 4`; `revision history latest: Rev 3`). Keep each evidence cell short.
- Every FAIL also becomes a row in **Errors** (HDR-3b goes to **Recommendations**), located by `Page header:`, `First-page header:`, `Footer:` or the revision history's section, and ending with what has to change: "Change the header to Rev. 3, or add the Rev 4 entry to §8.0."
- Every REVIEW becomes a bullet in **Not checked**, saying what to confirm and with whom.
- Never invent the correct value. If the header says 4 and the history says 3, you do not know which one is right: say both, and let the author decide.
