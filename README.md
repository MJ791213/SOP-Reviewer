# SOP Reviewer

Two Claude plugins for reviewing medical device SOPs. They do different jobs
on different documents.

| | `sop-qa-review` | `sop-compliance-content-review` |
|---|---|---|
| **For** | Pillar Biosciences SOPs that are established and about to be published | Draft, generic device SOPs that still need building up |
| **Question** | Is this file ready to release? | Does this content meet the standards, for any kind of device company? |
| **Checks** | File name = header · header revision = revision history · every listed update is in the content and correct · no contradictions · citations against Pillar's controlled standards list | ISO 13485:2016 clause by clause · the subject's standards and the markets' regulations · coverage of each device type · weakened requirements, vague terms, contradictions |
| **Input** | The controlled `.docx` or `.pdf`, and the previous revision when there is one | The draft as `.docx`, `.pdf` or `.md` |
| **Output** | Tables in the reply and a verdict | Tables in the reply, proposed wording, and a revised draft on request |

Use the second while the SOP is being written, and the first just before it
is released.

## Install in Claude Code

```bash
/plugin marketplace add MJ791213/SOP-Reviewer
```

```bash
/plugin install sop-qa-review@sop-reviewer
```

```bash
/plugin install sop-compliance-content-review@sop-reviewer
```

For a claude.ai account, upload each plugin's zip (built into `dist/` by
`tools/build_zips.py`).

## sop-qa-review

Six checks, every time:

1. **File name** against the page header: document id, title and revision must be the same. A shortened title or a "draft" / "copy" marker fails.
2. **Header and footer** in every header part, first-page headers included: one id, one title, one revision, page x of y from fields, the controlled-copy statement and the template id.
3. **Revision**: the header revision is the latest entry of the revision history table; entries in sequence, dated in order, complete.
4. **Revision history against the content**: every update the table lists is in the body, where it says, saying what it says. With the previous revision supplied, every substantive difference must have an entry.
5. **Internal consistency**: time limits, quantities, approvers, retention periods, definitions, cross-references and referenced documents do not contradict each other.
6. **Regulations and standards**: every citation is correct and at the edition on Pillar's controlled standards list; regulatory facts stated in the SOP are verified; the revision did not weaken a requirement.

Pillar's controlled standards list goes in
`plugins/sop-qa-review/skills/sop-qa-review/assets/controlled-standards-list.json`
(or is uploaded with the SOP). Until it is there, citations are compared with
the skill's own register and reported as "confirm".

## sop-compliance-content-review

| Layer | Applies |
|---|---|
| **ISO 13485:2016** | Always. All 72 sub-clauses of clauses 4-8 are in the requirement set. |
| Subject standards | From the SOP's subject (33 are mapped): ISO 14971:2019, IEC 62304, IEC 62366-1, the sterilization and biocompatibility families, the IVD standards. |
| Market regulations | 21 CFR 820 (QMSR) with Parts 803, 806, 821, 830, 11 and 4 for the US; IVDR 2017/746 and MDR 2017/745 for the EU. |
| Device types | IVD · active / electrical · software · patient contact · sterile · implantable · reusable · combination. For each, what an SOP on this subject has to cover. |
| Guidance | ISO/TR 24971, ICH, IMDRF, MDCG, GHTF, CLSI, MDSAP: support for a finding, never the basis of one. |

Every applicable requirement gets a status (Met, Partial, Not addressed,
Conflict, Not checked) with the section and sentence behind it. Every device
type gets a status (Covered, Partly covered, Not covered, Not relevant). Gaps
come with proposed wording, written as conditional clauses ("Where the device
is supplied sterile, …") so the SOP stays generic.

## Repository layout

```
.claude-plugin/marketplace.json         the catalog listing both plugins
plugins/sop-qa-review/                  plugin 1
plugins/sop-compliance-content-review/  plugin 2
shared/                                 files both plugins use (the source of truth)
tools/sync_shared.py                    copies shared/ into both plugins; --check verifies
tools/build_zips.py                     builds the two upload zips into dist/
```

Edit shared scripts, references and the standards register only in `shared/`,
then run `python3 tools/sync_shared.py`.

## Checks

```bash
python3 plugins/sop-qa-review/skills/sop-qa-review/examples/selftest.py
```

```bash
python3 plugins/sop-compliance-content-review/skills/sop-compliance-content-review/examples/selftest.py
```

Each builds fixture SOPs with planted defects and asserts the scripts still
surface every one.

## Limits

- The reviews assist a reviewer. They do not replace the approval signature, and a clean review is not a statement of compliance.
- The requirement files paraphrase clauses for review. They are not the text of the standards. Read the clause in the controlled copy before acting on a finding.
- The skills' register of current editions is a convenience aid with a confidence mark and a verification date per row. A company's controlled standards list overrides it.
