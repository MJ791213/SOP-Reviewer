# Check 5: the SOP does not contradict itself

An SOP that says two different things will be followed two different ways,
and each person will be able to show they followed the procedure. Auditors
find these quickly because they read the document start to finish, which the
people who use it every day no longer do.

A **contradiction** is two statements in the same SOP that cannot both be
followed. It is always an **error**, and it is reported by quoting both sides
with their sections. You never pick the right one.

## What to compare

Read the SOP once from start to finish, then go back over it with this list.
The places in the right-hand column are where the second statement usually is.

| Compare | Typical contradiction | Look in |
|---|---|---|
| **Time limits and intervals** | "within 30 days" in the procedure, "within 45 days" in the responsibilities; "annually" and "every 2 years"; calendar days in one place, working days in another | Procedure steps, responsibilities, flowchart, records table, attachments |
| **Quantities, limits, acceptance criteria** | 2–8 °C and 2–10 °C; n = 3 and n = 5; ≥ 95 % and > 95 % | Procedure, tables, forms referenced, definitions |
| **Who does it, who approves it** | QA Manager approves in §4, Regulatory Affairs Director approves in §5.5; "the originator" in one step and "the department manager" in the next | Responsibilities against every step |
| **Retention periods and record locations** | 7 years in the step, 10 years in the records table; "filed in the DHF" and "filed in the eQMS" | Procedure against Records |
| **Definitions against use** | A term defined one way and used another; two terms for one thing (nonconformance / nonconformity / deviation) with no statement that they are the same; a term defined and never used | Definitions against the whole body |
| **Scope against content** | Scope excludes a product line, site or activity that a step then covers; purpose says "all complaints", a step says "product complaints only" | Purpose and Scope against the procedure |
| **Sequence** | A step needs the output of a later step; approval comes before the review it approves; two steps carry the same number | Procedure, flowchart |
| **Flowchart against text** | A decision in the flowchart with no text; a different order; a different role | Flowchart, attachments |
| **Cross-references** | "see Section 5.7" and there is no 5.7; "Attachment B" and only Attachment A exists; a section reference that points to the wrong subject after renumbering | Whole body |
| **Referenced documents** | A form or procedure cited in a step and missing from References, or listed there and never used; one document cited under two numbers or two titles | Procedure against References / Related documents |
| **Standards and editions** | ISO 13485:2016 in References and ISO 13485:2003 in a step | References against the body (also check 6) |
| **Document identity inside the body** | The document's own number, title or revision repeated in the body and different from the header | Purpose, attachments, form titles |
| **Shall, should, may** | The same action required in one place and optional in another | Procedure against responsibilities |

## Reading the scan

`extract.json` → `consistency` holds **candidates**, never findings. Each is
two places to read side by side.

| Key | What it found | Before you report it |
|---|---|---|
| `quantity_conflicts` | Two similar sentences that state different values, or the same value once as calendar and once as working days | Confirm both sentences are about the same thing. "Retained for 7 years" and "reviewed every 2 years" are not in conflict. |
| `approval_conflicts` | Two sentences in which different roles approve the same thing | Confirm it is the same approval, and that the SOP does not intend two (review and approval; first and second signature). |
| `edition_conflicts` | One standard cited with two editions | Always a finding. |
| `missing_sections` | "Section 5.7" where the SOP has no such section | Check it is not a clause of a standard or a section of another document. |
| `missing_attachments` | "Attachment B", "Appendix 2" not found in the SOP | Attachments held as separate files are not missing: ask. |
| `cited_not_listed` | A document id used in the body and absent from the References section | A finding if the template requires every cited document to be listed. |
| `listed_not_cited` | A document id in References that the body never uses | A recommendation, not an error. |
| `defined_not_used` | A defined term that appears nowhere else | A recommendation, unless the term the body uses instead is undefined. |
| `roles_not_assigned` | A role that acts in the procedure and is absent from Responsibilities | A finding if the template has a Responsibilities section. |
| `quantities` | Every number-with-unit statement in the SOP, with its section | **Read this list in full.** The scan only pairs sentences that look alike; two statements of the same limit worded differently are for you to pair. |

The scan compares sentences that share words. It will not find a
contradiction between a table cell and a paragraph, between a flowchart and
the text, or between two differently worded statements of the same rule.
Those are found by reading. An empty scan does not mean a consistent SOP.

## What is not a contradiction

- **A general rule and a stated exception.** "Within 30 days, except reportable events, which follow §5.4."
- **Different things with different limits.** A 5-day clock for one event type and a 30-day clock for another.
- **Summary and detail.** Responsibilities says "QA approves"; the step says "QA Manager or designee approves".
- **A difference from another document.** This check is inside one SOP. If you can see that another procedure says otherwise, put it under Recommendations as something to confirm, and say you have not read that procedure.
- **A difference from a regulation.** That is check 6.

## Writing the table

| Sections | Statement A | Statement B | What to resolve |
|---|---|---|---|
| §5.5 / §6.0 | "retained for 7 years" | "retained for 10 years" | One retention period. Confirm against the record retention procedure. |

Every row also goes to Errors, in one line. If the review found no
contradiction, write one sentence saying what you compared, not an empty table.
