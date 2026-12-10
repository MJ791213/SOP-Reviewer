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

These were confirmed by Pillar QA on 2026-12-10 and read from a published work
instruction. They are stored in `assets/pillar-conventions.json`, and the
checks apply them unless the extractor is run with `--no-conventions`.

| Convention | How the checks apply it |
|---|---|
| **Document ids**: a type prefix, the QMS clause and a sequence number (`WI-7.4.3-01`, `QM-4.2.2-01`, `FM-4.2.4-02`); forms and templates (`Form-0001`, `FORM-0255`, `Form 0344`); a prefix and a number (`DES-0028`, `SRS-219`, `LB-0669`, `TP-0011`). | Ids with a standards body's prefix (ISO, IEC, CLSI, CFR…) are never read as document ids. `Form 0344`, `FORM-0344` and `Form-0344` are the same document. |
| **File name** = the header title, to the letter: `WI-7.4.3-01 - VERIFICATION OF PURCHASED PRODUCT.docx`. No revision in the file name. | FN-1 to FN-4. Same words in other capitals or punctuation is REVIEW with both strings quoted; a shortened or different title is a FAIL; a revision in the file name is REVIEW (FAIL when it is the wrong revision). |
| **Header**: logo, then the title `<id> - <TITLE>`, which is a field drawn from the eQMS title property (`##TITLE##`); below it `Rev. <n>` and `Page x of y`. There is no title on page 1 and no effective date in the document: Qualtrax holds it. | HDR-3 compares the header title with the `##TITLE##` property stored in the file. HDR-7 is N/A. HDR-8 compares the stored `##NUMBER##` and `##REVISION##` with the header. |
| **Header revision**: the major revision only (`Rev. 20`). | HDR-5 and FN-3 pass when the major revisions agree. Quote both values. |
| **Footer**: "Distributed Electronically / Hardcopy is Uncontrolled", the confidentiality statement, and "Doc. Template Form-0001 Rev. 10". Excel logs use Form-0002 Rev. 1. | FTR-2 and FTR-3 FAIL when the statement or the template id is absent. FTR-3 FAILs any other revision of Form-0001, and is REVIEW for a template the conventions file does not know. |
| **Revision history**: columns Rev, Description, Date, Name. No change-order column. | REV-2 passes with these four. REV-8 is N/A. |

If the user says a convention differs for the document in front of you, their
word replaces the row above. Say in the review which convention you applied.

**When the template is revised**, `assets/pillar-conventions.json` has to be
updated. Until it is, a document on the new template fails FTR-3. If the footer
shows a *higher* revision of Form-0001 than the file knows, ask whether the
template was revised before you report an error.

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
| **FN-1** File name id = header id | The document id in the file name, the id in the header | The file name has no document id, or a different one from the header | A file name with two ids is a FAIL: one file, one document. |
| **FN-2** File name title = header title | The whole file name against the whole header title (`WI-7.4.3-01 - VERIFICATION OF PURCHASED PRODUCT`) | The words differ, **including a shortened form** (`EQUIPMENT CLEANING` for `EQUIPMENT CLEANING AND MAINTENANCE`) | Same words but not the same string (capitals, hyphens, spacing) is REVIEW: quote both and let the author confirm the published name. An upload turns spaces into `_`; they are read as spaces. Read both strings yourself before passing: `HANDING` passes no spell-check. |
| **FN-3** File name revision = header revision | `Rev 4`, `Rev4`, `R04`, `v4` in the file name, the header revision | They differ | N/A when the file name states no revision, which is Pillar's convention. A matching revision in the file name is REVIEW: confirm the name the file will be published under. |
| **FN-4** No draft markers | `draft`, `copy`, `final`, `redline`, `tracked`, `(1)`, `v2 edits`… | Any is present | A file about to be published is not named a draft or a copy. |

## Header

| Check | What it reads | FAIL when | Notes |
|---|---|---|---|
| **HDR-1** Page header present | Every header part: default, first page, even page, per section | No header in any part | |
| **HDR-2** Document id | The `ABC-0000` ids in every header part, the footer and the file name | The header parts disagree, a part lacks the id, or the footer / file name carries a different id | A template id in the footer (`FRM-0001`) is left out: it identifies the template, not the document. |
| **HDR-3** Header title | Title-like text in each header part, against the eQMS title property (`##TITLE##`) stored in the file; on other templates, against the title on page 1 and the Word title property | The header title differs from the eQMS title property, or the header parts name the document differently | Pillar's header title is a field that shows the title it last cached. **If the title was changed in Qualtrax and the fields were not updated, the header still shows the old title**: that is the FAIL this check finds. The automated match ignores case and punctuation: read the two strings yourself before passing. |
| **HDR-3b** Word title property | `docProps/core.xml` title | It differs from the title on page 1 | Minor: a recommendation, not an error. It shows in search results and some eQMS indexes. |
| **HDR-4** Revision in header | `Rev.`-labelled values in each part; otherwise a bare header cell (`2`) that the revision history confirms | The header parts give different revisions, or one part lacks it | Confidence `inferred-corroborated` is a PASS: say the header has no `Rev` label and suggest the template add one. `uncorroborated` is REVIEW only. A cell holding a PAGE field is never read as a revision. |
| **HDR-5** Header revision = latest entry | The header revision against the **highest** revision in the history, not the last row | They differ | If only the minor part differs (header `8`, latest entry `8.02`), it passes with a note: Pillar's header may carry the major revision only. Quote both values. |
| **HDR-6** Page x of y | PAGE and NUMPAGES fields in header or footer parts (.docx); a "Page n of m" line on the pages (.pdf) | `Page 1 of 3` is typed text, or a PAGE field exists with no NUMPAGES | Typed page numbers do not renumber, so a page cannot be shown to belong to a complete copy. |
| **HDR-7** Effective date shown | An effective / issue / release date in the header or footer | — | N/A on Pillar's template: Qualtrax holds the effective date. REVIEW if absent on another template. |
| **HDR-8** eQMS properties agree with the header | `##NUMBER##` and `##REVISION##` stored in the file by Qualtrax, against the header id and revision | The stored number is another document's, or the header revision is **behind** the stored revision | Qualtrax rewrites these when it publishes, so a draft carries the properties of the revision it was started from. Header one above the stored revision: PASS. **More than one above: REVIEW** - confirm the draft was started from the current published revision and not from an older copy. Not emitted when the file has no such properties. |

## Footer

| Check | What it reads | FAIL when | Notes |
|---|---|---|---|
| **FTR-1** Footer present | Every footer part | No footer at all | A footer with only page fields is REVIEW: check by eye. |
| **FTR-2** Controlled-copy statement | "Distributed Electronically / Hardcopy is Uncontrolled" | Absent | A statement in other words ("Uncontrolled when printed") is REVIEW: the footer was retyped, or the document is on another template. |
| **FTR-3** Template / form id | `Doc. Template Form-0001 Rev. 10` | Absent, or Form-0001 at any revision other than the current one | A template the conventions file does not know is REVIEW. The current revision comes from `assets/pillar-conventions.json`: say in the review which template revision you checked against. |
| **FTR-4** Footer agrees with header | Any document id or revision the footer repeats, with the template reference removed | The footer gives a different id or revision from the header | A footer still saying the previous revision is the usual cause. |

## Revision history

| Check | What it reads | FAIL when | Notes |
|---|---|---|---|
| **REV-1** Table present | A body table with a revision column and a description or date column; preferred under a "Revision History" heading | No such table, or no entries | ISO 13485 4.2.4: changes and current revision status must be identified. |
| **REV-2** Columns | revision, date, description, author / approver, change order | No date or no description column | No author column is REVIEW: confirm the template. |
| **REV-3** Revisions in sequence | The revision values in table order | A revision is listed twice, numeric and letter schemes are mixed, the rows are not in revision order, or the **latest** value is not a revision (`Draft`) | A gap (1, 2, 4) is REVIEW: withdrawn, or missing? |
| **REV-4** Entries complete | Every row: revision, date, description, author | A cell is blank | The change-order column is REV-8's. |
| **REV-5** Dates | Each date, in revision order. `2025-02-11`, `11 Feb 2025`, `11Feb2025`, `01JUN2022` and `Feb 11, 2025` are all read | The **latest** entry is dated before an earlier revision, any date is after today, or the latest entry's date is not a date (`Pending approval`) | An **earlier** entry dated out of order is REVIEW: recommend correcting it in this revision and saying so in the new entry. A date like `03/04/2021` cannot be told apart day-first from month-first: REVIEW. When the table writes its dates in more than one format, the note recommends one format. Pass `--today` when reviewing for a fixed date. |
| **REV-11** History date vs eQMS publication date | The date of the entry for the revision Qualtrax last published (`##REVISION##`), against `##DATE_PUBLISHED##` | The latest entry is dated after its own publication | An earlier entry dated after its publication, or more than 120 days before it, is REVIEW: usually a wrong year. Not emitted when the file has no such properties. |
| **REV-6** Latest entry approvable | Revision, date, author, change order and description of the latest entry | `Draft`, `TBD`, `Pending …`, `XX`, `??` | A document cannot be approved with these in its revision history. |
| **REV-7** Descriptions checkable | Every description | — (REVIEW) | "Updated.", "Minor changes", "General revision" say nothing a reader can check against the body. The first entry should read "Initial release" (or the template's equivalent). |
| **REV-8** Change-order reference | The latest entry's change-order cell, when the column exists | Blank or a placeholder | No column is N/A. If the company's process requires a DCR / CO for every revision, recommend adding the column. |
| **REV-9** Cited sections exist | "Section 5.4", "§5.4", "§ 5.4", "clause 5.4" in each description | The **latest** entry cites a section this revision does not have | The latest entry must use **this** revision's numbering. When the title the entry names sits under another number, the evidence says which ("the title it names is section 6.10 here"). Two cases are left to you as REVIEW: a **numbered step** under an existing section (`§6.7.8` where 6.7 is the heading), which you open and confirm; and content **removed from** a section that no longer exists, which you confirm against the previous revision and recommend citing as "former §6.13". An older entry citing a renumbered section is REVIEW only: it records the numbering of its day. Do not recommend rewriting approved history. |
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
