# Check 6: regulations and standards

Pillar is an established IVD manufacturer with a controlled list of the
standards and regulations it works to. This check confirms that the SOP cites
them correctly and says nothing about them that is wrong. It is not a gap
analysis of the SOP against ISO 13485; a released SOP at an established
company was built against the standard once already. What goes wrong at
revision time is narrower, and it is what this check looks for.

## The four questions

| # | Question | Evidence |
|---|---|---|
| A | Is every standard and regulation cited by its correct designation, and at the edition Pillar's list gives? | `citations.json` → `citations` |
| B | Is it cited the same way everywhere in the SOP, and with no retired wording? | `citations.json` → `edition_conflicts`, `retired_wording` |
| C | Is every regulatory fact the SOP states correct: a clause number, a time limit, a retention period, a definition, a form or database name? | Your reading, verified against the references or the source |
| D | Did this revision remove or weaken something a regulation or standard requires? | `diff.json` (or the latest entry's claims), against the subject's requirements below |

## A. Citations against the controlled standards list

**Pillar's standards log is the authority**: FM-4.2.4-02 STANDARDS LOG, kept in
Qualtrax. A copy is loaded in `assets/controlled-standards-list.json`; its
`source_revision` and `source_date` say which revision. A log the user attaches
is passed with `--controlled-list` and replaces the copy. Name the revision you
used in the review's first paragraph.

The log is read in its own layout: Line ID | Body | Number | Description |
Revision | Category | Notes. What the reader does with it:

- "ISO (EN)" + "14971" + "2019; (EN: 2019+A11:2021)" is ISO 14971, edition 2019, amendment A11:2021. `EN ISO 14971:2019` and `ISO 14971:2019` both match it.
- "2022; (EN) 2021+A1:2025" gives two acceptable editions, 2022 and 2021.
- A CLSI row's "4th ed. 2025" is compared with the suffix the SOP cites: `EP05-A3` is the third edition, so it differs.
- A regulation (21 CFR 820, IVDR) has no edition: the text in force is the edition.
- A row whose Notes or Category say Legacy, superseded or withdrawn is not an active row. An SOP that cites only a legacy row is reported as EDITION DIFFERS with the log's note.
- FDA guidance listed by title only (Number "N/A") is found in the SOP by its title, under `guidance_cited_by_title`.
- A row the reader could not use is listed under `controlled_list.problems`. Report it as a note for the owner of the log, not as an error in the SOP.

Each result carries `list_lines`: quote the log's line number in the table.

| Result | Means | Report as |
|---|---|---|
| **OK** | The edition cited is the edition on the list. | One line in the table. |
| **EDITION DIFFERS** | The list gives a different edition, or marks the standard withdrawn. | Error, when the basis is the controlled list. |
| **NO EDITION CITED** | The SOP cites the standard undated and the list has an edition. | Follow Pillar's convention. If SOPs cite dated editions, an error; if they cite undated and defer to the list, a pass. Ask once if you do not know. |
| **NOT ON LIST** | The list does not carry it. | Error: either the standard is added to the list through its own process, or the citation is wrong. Do not judge which. |
| **UNVERIFIED** | No source could say. | Look it up, or report it under Not checked. Never guess. |

The `basis` of each row matters:

- **`controlled list`** — the result stands. Do not second-guess the list with the skill's register. If the register disagrees with the list (the list gives an edition the register calls superseded), that is a note for whoever owns the list, in Recommendations, not an error in this SOP.
- **`skill register - confirm against the controlled standards list`** — Pillar's list was not available for this citation. The result is a prompt, worded as one: "ISO 14971 is cited as :2007; the current edition is :2019. Confirm against the controlled standards list." A register row marked Unverified is never used at all.

A list that carries standards only does not make every regulation "not on
list": regulations then fall back to the register.

Also check by reading:

- **The designation is complete and correct**: `ISO 13485:2016`, not `ISO13485-2016` or `ISO 13485:2016(E)`; `IEC 62304:2006+AMD1:2015`, not "IEC 62304:2015"; `21 CFR Part 820`, not "21 CFR 820 QSR"; "Regulation (EU) 2017/746 (IVDR)", not "IVDR 2017/745".
- **The title matches the number.** A right number with another standard's title is a wrong citation.
- **National adoptions**: `EN ISO 13485:2016` and `ISO 13485:2016` are the same text with different front matter. Follow the list's form. An `EN ISO` edition can carry its own amendment year (`EN ISO 13485:2016/A11:2021`).
- **Clause numbers** exist in that edition and are about the subject they are cited for. In ISO 13485:2016: 8.2.2 complaint handling, 8.2.3 reporting to regulatory authorities, 8.3 nonconforming product, 8.5.2 corrective action, 8.5.3 preventive action. A clause number carried over from the 2003 edition is a wrong citation.

## B. Consistency of citation and retired wording

- The same standard with two editions in one SOP is an error regardless of which is right.
- Retired wording is an error in a document published now: "Quality System Regulation" or "QSR" for 21 CFR Part 820 (the QMSR took effect on 2 February 2026), the retired Part 820 section numbers (820.30, 820.100, 820.198…), "QSIT", the IVDD (98/79/EC) or MDD (93/42/EEC) cited as current law. See `us-qmsr.md` and `eu-ivdr-mdr.md` for what replaced each. A historical mention ("previously the QSR") is fine.

## C. Regulatory facts stated in the SOP

Every sentence that says what a regulation or standard requires is a fact to
verify: "MDRs are submitted within 30 calendar days (21 CFR 803.50)",
"records are retained for the lifetime of the device and not less than two
years (ISO 13485 4.2.5)", "serious incidents are reported within 15 days
(IVDR Article 82)".

1. Check it against the reference files: `us-qmsr.md` (QMSR, Part 803 text verified against the eCFR), `eu-ivdr-mdr.md`, `ivd-and-lab-standards.md`, `regulatory-currency.md`. Each says what was verified, when, and what was not.
2. If the references do not cover it, look at the source: ecfr.gov for the CFR, EUR-Lex for the regulations, the FDA guidance page. Standards are paywalled; say what you could not open.
3. Report one of: **Correct** (with the source), **Incorrect** (quote the SOP and the source: an error), **Could not verify** (Not checked, naming the source someone should open).

Do not report a fact as wrong from memory. A wrong correction in a QA review
is worse than a missed one.

## D. Did this revision weaken a requirement?

For each change in this revision (the latest entry's claims, and the diff when
there is one), ask whether the changed text is something a requirement rests
on. The usual ones for an IVD manufacturer:

| SOP subject | What must still be there after the change | Source |
|---|---|---|
| Document control | Review and approval before issue; changes and current revision identified; obsolete documents prevented from use; retention period | ISO 13485 4.2.4, 4.2.5 |
| Training | Competence determined; effectiveness evaluated; records | ISO 13485 6.2 |
| Design and development | Planning, inputs, outputs, review, verification, validation, transfer, changes, design file | ISO 13485 7.3; IVDR Annex II for the technical documentation |
| Risk management | Process across the life cycle; criteria; production and post-production information | ISO 14971:2019; ISO 13485 7.1 |
| Purchasing / suppliers | Evaluation and selection criteria; monitoring and re-evaluation; verification of purchased product; written agreement on notifying changes | ISO 13485 7.4 |
| Production / process validation | Validation of processes whose output cannot be verified; software used in production validated; revalidation | ISO 13485 7.5.6, 4.1.6 |
| Identification, traceability, UDI | Status identification; traceability; UDI where required | ISO 13485 7.5.8, 7.5.9; 21 CFR 830; the IVDR UDI provisions |
| Complaints | Receipt, evaluation, investigation decision with rationale, reporting to authorities, records | ISO 13485 8.2.2; 21 CFR 820.35 |
| Vigilance / MDR reporting | Reportability decision; time limits; records | 21 CFR 803; IVDR Articles 82–85; ISO 13485 8.2.3 |
| Nonconforming product | Identification, segregation, disposition, concession with justification, rework, action after delivery | ISO 13485 8.3 |
| CAPA | Review, cause, action, verification that action has no adverse effect, effectiveness review | ISO 13485 8.5.2, 8.5.3 |
| Internal audit | Programme, criteria, auditor independence, follow-up | ISO 13485 8.2.4 |
| Management review | Planned intervals, the listed inputs and outputs | ISO 13485 5.6 |
| Labelling | Label and IFU content; symbols; language | IVDR Annex I Chapter III; ISO 18113 series; ISO 15223-1; 21 CFR 809.10 |
| Performance evaluation / studies | Scientific validity, analytical and clinical performance; study standards | IVDR Annex XIII; ISO 20916; CLSI guidelines on the list |
| Stability | Shelf-life, in-use and transport stability claims supported | ISO 23640; CLSI EP25 |
| Post-market surveillance | Plan; PSUR or PMS report by class; PMPF | IVDR Articles 78–81, Annex III |
| Software / computerised systems | Life-cycle process for device software; validation of QMS software; electronic records and signatures | IEC 62304; ISO 13485 4.1.6; 21 CFR Part 11 |

Clause titles above are from the skill's reference files; treat each as a
pointer to open, not as quoted text.

A change that removes one of these, or loosens it past what the source allows
(a reporting clock lengthened beyond the regulation's; an approval dropped;
"shall" made "should" on a required record), is an **error**: quote the old
and new text and name the requirement. A change that tightens a requirement
is never an error under this check.

If the SOP as a whole looks short of a requirement in a way this revision did
not cause, say so in one line under Recommendations and suggest a
`sop-compliance-content-review`. Do not turn this review into a gap analysis.

## Markets

Pillar's markets decide which regulations a citation has to satisfy.

- **Every document**: the United States (21 CFR 820 QMSR, 803, 806, 809, 830, Part 11) and the European Union (IVDR).
- **Some products**: Japan and other regions, at present mainly as investigational use only (IUO) and research use only (RUO) products. Check another region's requirements only when the SOP names that region, and report anything you could not verify. Do not add a requirement for a market the SOP does not name.
- **IUO and RUO products**: when the SOP covers them, check that it keeps them apart from the IVD products. In the US, their labelling statements are set by 21 CFR 809.10(c), and FDA's guidance "Distribution of In Vitro Diagnostic Products Labeled for Research Use Only or Investigational Use Only" (25 November 2013) describes what FDA looks at. An SOP that lets an RUO or IUO product be promoted, labelled or supported as if it were for clinical diagnostic use is an error to raise, whatever the market.
- The standards log carries no Japanese regulation (the PMD Act, MHLW Ministerial Ordinance No. 169) at the revision loaded. If an SOP cites one, it is NOT ON LIST: report it, and do not judge the citation's edition from memory.

## Writing the table

| Citation (as written) | Section | Controlled list | Result |
|---|---|---|---|
| ISO 13485:2003 | §5.2 | ISO 13485:2016 | Edition differs |

Then, below the table, the stated regulatory facts you verified, one line
each with the source, and the changes checked under D. Errors go to Errors;
"confirm" items based on the register go to Recommendations with the word
"confirm"; anything unverifiable goes to Not checked.
