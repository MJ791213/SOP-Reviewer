# Is this a usable procedure? — the non-regulatory half of the review

A gap against a clause is one kind of defect. The other kind is an SOP that
cites everything correctly and still cannot be followed. Both reach the same
report; `assets/requirements/sop-structure.json` holds the 18 criteria the
screen uses.

## The two questions that decide error versus recommendation

1. **Could two trained users follow this and do the same thing?** If not, and
   the difference matters to the product or the record, it is an error.
2. **Does the SOP let someone skip something the standard does not allow to be
   skipped?** If yes, it is an error, and usually the most consequential
   finding in the review.

Everything else — clearer tables, better wording, a definitions section, a
flowchart — is a recommendation.

## The structural parts

| Part | Error if |
|---|---|
| Identification (number, title, revision, date, header, footer) | A page cannot be identified, or the header disagrees with the body. The file name, header and footer are checked in detail by `sop-qa-review` before release; here, only note an identification defect you happen to see. |
| Purpose | Absent, or so vague the SOP's own scope cannot be derived. |
| Scope | Absent, or it is unclear which products, sites or activities are bound. An exclusion of a clause with no justification is an error (ISO 13485 4.2.2). |
| Responsibilities | A step requires approval and no role is named; or the approver is the performer where the standard requires independence. |
| Definitions | A term is redefined in a way that conflicts with the standard or regulation ("complaint", "nonconformity", "validation", "serious incident", "lot"). |
| References | A reference does not resolve, or a standard needing an edition is cited without one. |
| Procedure steps | A step is missing, out of order, or impossible as written; a decision point has no criterion. |
| Records | The SOP creates records and never says which, where or for how long. |
| Forms | A step requires a form that does not exist or has no controlled number. |
| Training | Absent where the activity plainly requires qualified personnel. |
| Revision history | Absent, or the header revision does not match its latest row, or an entry claims a change the body does not contain. Checked in detail by `sop-qa-review` before release. |
| Approval | No evidence of approval before issue; no effective date. |
| Safety | Hazardous work with no precautions, PPE or disposal requirements. |

## Normative language

| Written as | Means | Finding when |
|---|---|---|
| shall / must | requirement | A recommendation is written as "shall" and the company cannot meet it — recommendation to soften. |
| should | recommendation | **A mandatory requirement is written as "should".** That is an error: it is not enforceable and an auditor will read it as optional. |
| may | permission | A requirement is written as "may", or a discretion is given over something the standard does not allow to be waived — error. |
| will | ambiguous | Mixed with "shall" in the same SOP — recommendation to standardise. |

`extract.json` → `normative.counts` gives the tallies and
`normative.statements` every normative sentence with its section, so a
"should" that should be a "shall" can be found rather than guessed at.

## Undefined qualifiers

`extract.json` → `vague_terms` lists every occurrence of "as appropriate",
"as necessary", "timely", "periodically", "promptly", "adequate",
"significant", "representative", "at the discretion" and the rest, with the
sentence it sits in.

Sort them yourself into two piles:

- **Governs a decision → gap.** "Complaints shall be investigated in a timely manner" with no timeframe. "Changes shall be validated where significant" with no significance criteria. "A representative sample shall be taken" with no sampling basis. These are unverifiable and an auditor cannot sample against them.
- **Descriptive → recommendation or nothing.** "Store in a suitable container", "attach as appropriate". A trained user does the right thing and no record depends on it.

Do not dump the whole `vague_terms` list into the report. A review with 40 rows
of "as appropriate" is a review nobody acts on. Pick the ones that govern
decisions, and say how many you set aside.

Note also that several standards use these words themselves — "as appropriate",
"where applicable", "proportionate to the risk". An SOP echoing the standard's
own conditional wording is not defective for doing so; the question is whether
the SOP says **who decides and on what basis**.

## Internal consistency

The most common and most convincing finding in this whole review, because it
needs no external source: two sections of the same SOP that say different
things. Look for:

- the same interval, limit or threshold stated twice, differently;
- the approver named differently in the responsibilities section and in the step;
- a flowchart that does not match the narrative;
- a cross-reference to a section that has moved or does not exist;
- a record named in the procedure but absent from the records section, or the reverse;
- the same standard cited with two different editions.

Quote **both** sides with both section numbers, and let the reviewer decide
which controls. Never choose for them.

## Things that are not findings

Say none of these:

- "This does not follow our SOP template." You were not given the template.
- "The SOP should cite ISO 13485 clause numbers." Nothing requires it, and it is at most a recommendation for traceability.
- "This section is too long / too short."
- "The SOP does not mention [clause]" where the clause is plainly covered by another procedure in the QMS — unless the SOP claims to cover it. Say instead that it appears to sit elsewhere and was not given to you.
- A numbering gap or a stale cross-reference reported as a defect when it is explained by a section having been added or removed in this revision. Without the previous revision you cannot tell. That comparison is the `pillar-doc-review` / `doc-revision-review` skill's job — point at it rather than guess.
