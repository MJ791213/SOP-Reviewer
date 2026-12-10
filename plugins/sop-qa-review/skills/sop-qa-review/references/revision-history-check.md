# Check 4: the revision history against the content

The revision history tells the reader what changed in this revision. People
are retrained on the basis of it, the change order is assessed on the basis
of it, and an auditor reads it before the SOP. So each update it lists must
be in the content, where it says, saying what it says. And nothing may have
changed that it does not list.

There are two directions, and both are errors when they fail:

| Direction | The question | Needs |
|---|---|---|
| **Listed → content** | Is every update the latest entry lists present in the body, and correct? | The current revision only |
| **Content → listed** | Is every substantive difference from the previous revision described by the latest entry? | The previous revision as well |

## Listed → content: every time

`extract.json` → `document_control.latest_entry_claims` splits the latest
entry's description into its claims, with any section each one cites and
whether that section exists. For **each** claim:

1. Go to the section it names. If it names none, find where the subject is dealt with.
2. Read what the SOP now says there, and compare it with the words of the claim.
3. Give one of these results, with the quote:

| Result | When | Reported as |
|---|---|---|
| **Present and correct** | The body says what the entry says. | A row in the table. |
| **Present, but differs** | The change is there but not as described: the entry says "within 1 working day", the body says "within 2 working days"; the entry names §5.3 and the change is in §5.4. | Error. Quote both. |
| **Not found** | The section does not exist, or it does and says nothing of the kind. | Error: "listed in the revision history, not found in the content". |
| **Cannot be checked** | The entry is too vague to test: "General update", "Minor changes", "Updated per CO-0123". | Error for the latest entry: it tells the reader nothing they can verify. Ask for the entry to say what changed and where. |

"Correct" has three parts. Check all three for every claim:

- **The value.** A number, limit, interval, role or document number in the entry is the same in the body.
- **Everywhere.** The change was carried through. If the entry says the investigation period is now 45 days, look for every other place the period is stated: the flowchart, the responsibilities, the records table, the definitions, an attachment. A change made in one place and left in another is the most common defect in a revised SOP. It is an error under check 5 as well; report it once, here, and say where the old value survives.
- **The requirement.** The change did not remove something a regulation or standard requires: a record, an approval, a time limit, a verification step. If it did, report it under check 6.

Special wordings:

- **"Administrative changes only" / "Editorial" / "Formatting"** means no requirement, value, responsibility or record changed. With the previous revision, `diff.json` → `administrative_only_claimed` is true and every substantive difference is then a finding. Without it, say you could not confirm it.
- **"Initial release"** has nothing to check against. Checks 5 and 6 carry the review.
- **"Periodic review, no changes"** means the body is identical to the previous revision. Confirm with the diff when you have it.
- **A change-order number alone** ("per DCR-0456") is not a description. The reader of the SOP cannot see the DCR.

Older entries describe changes that are already built in. Check one only if
the current text contradicts it.

## Content → listed: when the previous revision is supplied

Run `diff_revisions.py` (SKILL.md Step 2). It writes `diff.json`:

| Key | Holds |
|---|---|
| `changes` | Every difference in the body: `kind` (reworded, added_text, removed_text, section_added, section_removed, renumbered), the old and new sentence, `numeric_deltas`, `substantive`, and `claimed_by` |
| `claims` | Each claim of the latest entry with `supported_by`: the differences that match it |
| `done_not_claimed` | Substantive differences that no claim matched |
| `claimed_not_done` | Claims with no difference behind them |
| `administrative_only_claimed` | The latest entry says the changes are editorial |
| `warnings` | For example, sections that could not be paired |

Read it in this order:

1. **`claimed_not_done`.** For each, look in the new revision yourself before reporting. The matching is by section number and shared words: a claim worded very differently from the text it changed can be missed.
2. **`done_not_claimed`.** For each, decide whether it needs an entry:

| Needs an entry | Needs none |
|---|---|
| A changed number, limit, interval, time period, temperature, quantity | Spelling, grammar, punctuation |
| A changed role, approver or responsibility | Renumbering that follows from an added section the entry lists |
| A step, check, record or form added or removed | A sentence reworded with the same meaning |
| `shall` weakened to `should` or `may`, or the reverse | Formatting, pagination, the header, the table of contents |
| A referenced document, standard or edition changed | The revision history table itself |
| A definition changed | |
| A section removed | |

3. **`claims` → `supported_by`.** A match is not a verdict. Read the old and new sentence and confirm the difference is what the claim says, including the value.
4. **`changes` where `substantive` is false.** Skim them. The flag is a keyword test; a reworded sentence can change the meaning without tripping it.

A difference the entry should list and does not is an **error**: the
revision history misrepresents the revision, and the change order that
approved it did not see that change.

The script refuses when the files look swapped (the "old" file carries the
higher revision). Do not use `--force` to get past it unless the user confirms
the order.

## Without the previous revision

Say so in the first paragraph and under Not checked: "The previous revision
was not supplied, so the review confirms that each listed update is in the
content, but cannot confirm that nothing else changed." Then do the
listed → content direction fully.

## Writing the table

One row per claim of the latest entry, then one row per unlisted difference:

| Revision history says | In the content | Result |
|---|---|---|
| The claim, quoted | Section and quote of what the body says now (and the previous wording, if you have it) | Present and correct / Present, but differs / Not found / Cannot be checked / **Changed, not listed** |

Everything other than "Present and correct" also becomes a row in Errors,
ending with what has to change: "Add the change of the investigation period
from 30 to 45 calendar days (§5.3) to the Rev 3 entry, or restore 30 days."
Never choose between the two for the author.
