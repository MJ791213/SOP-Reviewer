# Output format

The review is a reply, not a file. Nothing is written back into the SOP and no
copy of it is produced. The scripts write JSON into the scratchpad for you to
read; that is working material, not output.

## The reply, in this order

1. **Context and verdict**, one short paragraph: the document reviewed (id, title, revision, file name), what you were given (previous revision or not; Pillar's controlled standards list or the skill register), the conventions you applied, and the verdict in one sentence: **Ready to publish**, **Ready after the corrections below**, or **Not ready** (with the count of errors).
2. **Document control** table — file name, header, footer, revision history.
3. **Revision history against the content** table.
4. **Internal consistency** table.
5. **Regulations and standards** table.
6. **Errors** table — `Section | Error`.
7. **Recommendations** table — `Section | Recommendation`.
8. **Not checked** — a bullet per check you could not complete.
9. One closing line: these are findings for the reviewer; the approval decision and the correct values are the author's and QA's.

Nothing else. No restatement of the SOP, no description of what the scripts
did.

The verdict follows from the tables: **Ready to publish** only when there is
no error and nothing material under Not checked. Any error makes it at best
"Ready after the corrections below". A wrong document id, a header revision
that disagrees with the revision history, a change that is not in the
revision history, or a contradiction on a limit or an approver makes it
**Not ready**.

## 1. Document control

One row per check from `extract.json` → `document_control.checks`, grouped
File name, Header, Footer, Revision history. Results are PASS, FAIL, REVIEW,
N/A. The evidence is what was read, quoted short.

```
| Area | Check | Result | Evidence |
|---|---|---|---|
| File name | File name title = header title | FAIL | file name: "Training"; header: "Training and Competence Procedure" |
| File name | File name revision = header revision | PASS | file name Rev 4; header Rev. 4 |
| Header | Document id in every header part | FAIL | header: QSP-0043; first-page header: QSP-0034 |
| Header | Header revision = latest revision history entry | FAIL | header Rev. 4; latest entry Rev 3 |
| Footer | Controlled-copy statement | FAIL | none found in any footer part |
| Revision history | Dates valid and in order | FAIL | Rev 2 dated 03/04/2021, before Rev 1 (2022-01-10) |
```

Show every check, passes included: the reader needs to see what was verified,
not only what failed. For a markdown export, collapse the header and footer
checks into one row: `Header and footer | REVIEW | not present in a markdown
export; send the controlled .docx or .pdf`.

## 2. Revision history against the content

One row per claim of the latest entry, then one row per difference the entry
does not list (only when the previous revision was supplied). Wording and
results are set out in `revision-history-check.md`.

```
| Revision history says (Rev 3) | In the content | Result |
|---|---|---|
| "Section 5.1: complaints logged within 1 working day" | §5.1: "logged in the complaint log within 1 working day of receipt" (Rev 2: "2 working days") | Present and correct |
| "Added section 5.6 Trending" | No §5.6. §5.5 Closure is followed by §6.0 Records | Not found |
| — | §5.3: "within 45 calendar days" (Rev 2: "30 calendar days") | Changed, not listed |
```

Head the table with what it was checked against: "Checked against Rev 2
(supplied)" or "Previous revision not supplied: listed updates checked against
the content only".

## 3. Internal consistency

```
| Sections | Statement A | Statement B | What to resolve |
|---|---|---|---|
| §5.5 / §6.0 | "retained for 7 years" | "retained for 10 years" | One retention period |
| §4.0 / §5.5 | "The Quality Assurance Manager shall approve the closure" | "The Regulatory Affairs Director shall approve the closure" | Who approves closure |
| §5.2 | "see Section 5.7" | There is no Section 5.7 | The reference |
```

If none was found, one sentence: "No contradiction found. Compared: time
limits, quantities, approvers, retention, definitions, cross-references and
referenced documents."

## 4. Regulations and standards

```
| Citation (as written) | Section | Controlled list | Result |
|---|---|---|---|
| ISO 13485:2016 | §7.0 | ISO 13485:2016 | OK |
| ISO 13485:2003 | §5.2 | ISO 13485:2016 | Edition differs; also cited as :2016 in §7.0 |
| "21 CFR Part 820 Quality System Regulation" | §7.0 | — | Retired title: Part 820 is the Quality Management System Regulation since 2 February 2026 |
```

The third column is headed **Controlled list** when Pillar's list was used,
and **Skill register (confirm)** when it was not. Never present a register
result under the controlled-list heading. Below the table, when there are any:

- **Regulatory facts verified**, one line each: the SOP's statement, Correct / Incorrect, the source.
- **Changes checked against requirements**, one line each: the change, the requirement, whether it still holds.

## 5. Errors and Recommendations

Exactly these columns:

```
| Section | Error |
|---|---|
| File name | The file name gives the title as "Training"; the page header gives "Training and Competence Procedure". Make them the same. |
| Revision history §8.0 | The Rev 3 entry lists "Added section 5.6 Trending". There is no section 5.6. Add the section, or remove the claim from the entry. |
| §5.3 | The investigation period changed from "30 calendar days" (Rev 2) to "45 calendar days" and the Rev 3 entry does not list it. Add it to the entry, or restore 30 days. |
```

```
| Section | Recommendation |
|---|---|
| §3.0 Definitions | "Adverse event" is defined and not used anywhere in the SOP. Remove it, or use it where §5.4 says "reportable event". |
```

### Which table

> **An error must be fixed before the SOP is published.**
> **A recommendation is optional; the SOP is correct either way.**

**Errors** — every FAIL of the document control checks (HDR-3b excepted); a
listed update that is not in the content or differs from it; a substantive
change the revision history does not list; an untestable latest entry; a
contradiction; a reference to a section, attachment or document that does not
exist; a citation whose edition differs from the controlled list or that is
not on it; one standard cited with two editions; retired wording; an
incorrect regulatory fact; a change that removes or weakens a requirement; a
placeholder (`TBD`, `XX`, highlighted text, a comment) left in the file.

**Recommendations** — the Word title property (HDR-3b); a document listed in
References and never cited; a defined term never used; an ambiguous date
format; wording that is accurate but vague; a citation result that rests on
the skill register ("confirm against the controlled standards list");
anything about the SOP's wider compliance that this revision did not cause.

### Writing the rows

- Start with the location: `File name:`, `Page header:`, `First-page header:`, `Footer:`, `Revision history §8.0:`, `§5.3:`, `§5.5 / §6.0:`.
- Quote the SOP. For a conflict, quote both sides.
- End with what has to happen, as a choice when you do not know which side is right: "Change §6.0 to 7 years, or §5.5 to 10 years."
- One finding per row. A finding appears once in Errors even if two checks found it.
- Give old → new where both are known: `30 calendar days → 45 calendar days`.
- **Never invent** a document number, revision, date, name, clause number, edition or value. Write `[TBD – author to confirm]`.
- Order: document identity first (file name, header, revision), then revision history against content, then contradictions, then standards.

If there are no errors, write `No errors found by the checks that were
performed.` and keep the Not-checked list.

## 6. Not checked

A bullet each, in plain words:

- the previous revision, when it was not supplied: nothing confirms that only the listed updates changed;
- Pillar's controlled standards list, when it was not available: citations were compared with the skill register only;
- each document control check that came back REVIEW, with what to confirm and with whom;
- every header and footer check, when the SOP came as a markdown or text export;
- whether the template revision in the footer is the current one;
- the documents the SOP references (procedures, forms, attachments held separately): not read, so their numbers, titles and what they say were not confirmed;
- any regulatory fact you could not verify, naming the source to open;
- anything unreadable: a scanned page, an embedded image of a flowchart, a table that did not extract.
