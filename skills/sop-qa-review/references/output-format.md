# Output format

The review is a reply, not a file. Nothing is written back into the SOP and no
copy of it is produced. The scripts write JSON into the scratchpad for you to
read; that is working material, not output.

## The reply, in this order

1. **One paragraph of context**: the document reviewed (id, revision, title), what subject you classified it as and on what basis, the markets and product type you applied, and anything you assumed rather than were told. If the subject was ambiguous, say so here.
2. **Document control** table — every header, footer and revision history check, with its result and the evidence.
3. **Applicability** table — what the SOP was measured against, and what was excluded and why.
4. **Clause coverage** table — one row per applicable requirement that is not fully met, with its status.
5. **Errors** table — `Section | Error`.
6. **Recommendations** table — `Section | Recommendation`.
7. **Not checked** — a bullet per check you could not complete, when there are any.
8. One closing line: these are findings for the reviewer, not approved content; every clause and edition needs confirming against the controlled copy and the controlled standards list.

Nothing else. No restatement of the SOP, no description of what the scripts
did, no per-requirement walkthrough of the ones that passed.

## Document control

One row per check from `extract.json` → `document_control.checks`, grouped
Header, Footer, Revision history, plus one row for the body check of the
latest entry's claims. Results are PASS, FAIL, REVIEW, N/A. The evidence is
what was read, quoted short.

```
| Area | Check | Result | Evidence |
|---|---|---|---|
| Header | Document id in every header part | FAIL | header: QSP-0043; first-page header: QSP-0034 |
| Header | Header revision = latest revision history entry | FAIL | header Rev. 4; latest entry Rev 3 |
| Header | Page x of y | FAIL | "Page 1 of 3" typed in the footer; no PAGE / NUMPAGES fields |
| Footer | Controlled-copy statement | REVIEW | none found; confirm whether the template requires one |
| Revision history | Dates valid and in order | FAIL | Rev 2 dated 03/04/2021, before Rev 1 (2022-01-10) |
| Revision history | Latest entry's changes present in the body | FAIL | "Revised section 7.3 retraining interval": no §7.3 exists |
```

Show every check, passes included: the reader needs to see what was verified,
not only what failed. Every FAIL is repeated as a row in Errors (HDR-3b, the
Word title property, goes to Recommendations); every REVIEW is a bullet under
Not checked. For a markdown export, collapse the header and footer checks into
one row: `Header and footer | REVIEW | not present in a markdown export`.

## Applicability

```
| Standard / regulation | Applied because | Status |
|---|---|---|
| ISO 13485:2016 | Backbone for every SOP in the QMS; clauses 4.2.3-4.2.5, 6.2, 7.1, 7.3.3, 8.2.1 for this subject | Applied |
| ISO 14971:2019 | The SOP's subject is risk management | Applied |
| 21 CFR 820 (QMSR) | The SOP cites 21 CFR Part 820 and the product is US-marketed (assumed — confirm) | Applied |
| IVDR 2017/746 | EU market not confirmed | Not applied — confirm |
| 21 CFR Part 11 | The records this SOP creates may be electronic; not confirmed | Not applied — confirm |
```

Three statuses only: **Applied**, **Not applied — confirm**, **Not applied**
(with the reason). A reader has to be able to see what the review did not look
at.

## Clause coverage

One row per requirement that is **not fully met**. Met requirements do not get
a row; the applicability table already says they were screened.

```
| Requirement | What it requires | Where in the SOP | Status | Gap |
|---|---|---|---|---|
| ISO 14971:2019 §7.2 | The implementation of each risk control AND its effectiveness are both verified | §5.4 | Partial | §5.4 requires the implementation to be verified and recorded. There is no requirement to verify that the control is effective in reducing the risk. Add it as a separate step with its own record. |
| ISO 14971:2019 §8 | Overall residual risk evaluated against a method and criteria defined in the plan; significant residual risks disclosed to users | not present | Not addressed | The SOP evaluates residual risk per hazardous situation (§5.5) and stops. Add the overall evaluation, its method and criteria in §5.1, and the disclosure of significant residual risks in the IFU. |
```

Four statuses:

| Status | Means |
|---|---|
| **Met** | Only used in the summary count, not as a row. |
| **Partial** | Addressed, but not everything the requirement asks for. Say which part is missing. |
| **Not addressed** | Nothing in the SOP addresses it. |
| **Conflict** | The SOP says something that contradicts the requirement, or weakens it. The most serious status. |
| **Not checked** | You could not read what the check needed. Goes in the Not-checked list, not here. |

Order the table by severity: Conflict, then Not addressed, then Partial.

**Never give a status you did not read the section for.** The keyword screen's
`none` is where to look, not a finding; its `evidence` is a mention, not
compliance. The ISO 14971 7.2 row above is exactly the case: the screen finds
"verify the implementation" and reports evidence, and the requirement is still
only half met.

## Errors and Recommendations

Exactly these columns:

```
| Section | Error |
|---|---|
| §5.1 | The risk management plan is optional: "a risk management plan may be prepared at the discretion of the Project Manager". ISO 14971:2019 clause 4.4 requires the risk management activities to be planned and the plan to be in the risk management file for every device. Make the plan mandatory. |
```

```
| Section | Recommendation |
|---|---|
| §7 References | Cite each standard with its edition and, for EU use, the EN adoption (EN ISO 14971:2019/A11:2021). Bare citations go stale silently. |
```

### Which table

> **An error is something the reviewer is obliged to act on before approval.**
> **A recommendation is something they may act on, and the SOP is correct
> either way.**

If you cannot decide, ask whether the SOP would be defective if it were
released as it stands.

**Errors** — a gap against a mandatory requirement (Conflict, Not addressed, or
a Partial that leaves a required element out); a discretion over something the
standard does not allow to be waived; a mandatory requirement written as
"should"; a definition that contradicts the governing standard; two sections
that conflict; a superseded or retired citation; a reporting clock or retention
period that is wrong; a reference that resolves to nothing; a placeholder left
in a released revision; a record the standard requires that the SOP does not
create.

**Recommendations** — clearer structure or display; wording that is accurate
but vague; consistency; a definitions or records section worth adding; clause
traceability worth adding; guidance worth citing; an undefined qualifier that
does not govern a decision.

Every Error row must trace to a clause-coverage row or to a document defect you
can quote. An Error with no evidence behind it does not belong in the review.

### Writing the rows

- Start with the location: `§5.2:`, `§7 References:`, `Page header:`, `Document-wide:`.
- Quote the SOP. A finding the author cannot find in their own document gets argued with, not fixed.
- Name the requirement by standard, edition and clause: `ISO 14971:2019 clause 7.2`, not "the risk standard".
- End with what has to happen. "Add X to §5.4" beats "§5.4 is inadequate".
- One finding per row. Three problems in one section means three rows.
- Give old → new where both are known: `7 years → lifetime of the device, minimum 2 years from release`.
- **Never invent** a document number, revision, date, name, clause number or value. Write `[TBD – author to confirm]`.
- Mark inference as inference. "No overall residual risk evaluation exists in this SOP" is a fact. "The author probably intended §5.5 to cover it" is an inference and must say so.
- Regulatory and edition findings end with `Confirm against the controlled standards list.`
- Two columns only. Severity is carried by the row order.

If there are no errors, write `No errors found by the checks that were
performed.` and keep the Not-checked list. An empty Errors table must never
read as "nothing is wrong" when it means "not looked at".

## Not checked

A bullet each, in plain words, for anything you could not do:

- a requirement set that applies but has no requirement file, so it was judged by hand from the reference markdown — or not at all;
- a conditional standard whose condition the user has not confirmed;
- a citation whose current edition could not be confirmed;
- a clock, limit or retention period you could not verify;
- a section you could not read (a scanned PDF, an unreadable table, a missing attachment);
- the previous revision, which was not supplied, so the revision history could only be checked against the body, not against what actually changed;
- every header and footer check, when the SOP came as a markdown or text export;
- each document control check that came back REVIEW, with what to confirm;
- the company's controlled standards list, template and quality manual, which you do not have — so an apparent gap may be covered by another procedure.

That last one belongs in nearly every review of a single SOP. Say it once,
plainly.
