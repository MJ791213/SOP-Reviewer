# SOP Reviewer — standards and regulatory alignment

A Claude Code plugin that reviews a medical device / IVD **SOP** against the
standards and regulations that actually apply to it.

## What it does

`sop-standards-review` acts as a QA / RA specialist and answers two questions:

1. **What is this SOP measured against?** ISO 13485:2016 is the backbone for
   every SOP. The subject of the SOP adds the rest, and the markets add the
   regulations.
2. **Does it meet them, clause by clause?** Every applicable requirement gets a
   status — Met, Partial, Not addressed, Conflict or Not checked — with the
   section and the sentence behind it.

| Layer | Applies |
|---|---|
| **ISO 13485:2016** | Always. All 72 sub-clauses of clauses 4-8 are in the requirement set. |
| Always-on clauses | 4.2.3, 4.2.4, 4.2.5, 6.2 — the SOP is a controlled document, it makes records, it needs competent people. |
| Subject standards | **ISO 14971:2019** for risk management, **IEC 62304** for software, IEC 62366-1 for usability, ISO 20916 / ISO 14155 for studies, ISO 15189 / 17511 / 18113 / 23640 / 15223-1 for IVD subjects, the sterilization family, CLSI. |
| Market regulations | **21 CFR 820 (QMSR)** with Parts 803, 806, 821, 830 and Part 11 for the US; **IVDR 2017/746** or **MDR 2017/745** for the EU. |
| Guidance | ISO/TR 24971, ISO/TR 20416, **ICH** Q9(R1) / E6(R3), **IMDRF**, MDCG, GHTF, **MDSAP** — support for a finding, never the basis of one. |

33 SOP subjects are mapped, from risk management and design control to
labelling and UDI, supplier control, process validation, vigilance reporting,
method validation, stability, clinical performance studies and cybersecurity.
Each carries its ISO 13485 clauses, its extra standards, and the defect that
subject is known for.

The output is **tables in the reply**: an applicability table (including what
was *not* applied and why), a clause coverage table, an Errors table, a
Recommendations table, and an explicit Not-checked list. No file is produced
and the SOP is never modified.

## Install

```bash
/plugin marketplace add MJ791213/SOP-Reviewer
```

```bash
/plugin install sop-reviewer@sop-reviewer
```

Then upload an SOP and ask for a review, or invoke it directly:

```
/sop-reviewer:sop-standards-review
```

## Use

Upload the SOP (`.docx`, `.pdf`, or a `.md` / `.txt` export) and say which markets it covers. The review
is better for knowing four things, and will ask or state its assumption for
each: the SOP's subject, the markets, whether the product is an IVD or a
device, and whether the records are electronic.

Run the pipeline by hand if you want the working data:

```bash
python3 scripts/extract_sop.py MY-SOP.docx --out /tmp/review
```

```bash
python3 scripts/map_standards.py --extract /tmp/review/extract.json --out /tmp/review --markets us,eu --product ivd
```

```bash
python3 scripts/screen_coverage.py --extract /tmp/review/extract.json --applicability /tmp/review/applicability.json --out /tmp/review
```

```bash
python3 scripts/map_standards.py --list-types
```

## Layout

```
.claude-plugin/
  plugin.json                      plugin manifest
  marketplace.json                 marketplace manifest
skills/sop-standards-review/
  SKILL.md                         the review workflow
  scripts/
    docx_common.py                 shared .docx traversal (headers, heading numbers, tables)
    extract_sop.py                 header/title/revision, section tree, normative sentences,
                                   vague terms, citations, roles, records, topic signals
    map_standards.py               subject -> applicable standards; conditional sets by market
    screen_coverage.py             keyword/phrase screen of every applicable requirement
  references/
    applicability-map.md           how to route an SOP to its standards
    iso13485-2016.md               the 28 documented procedures; the clauses most often missing
    iso14971-2019.md               the nine defects always present; what 14971 does NOT require
    us-qmsr.md                     QMSR structure, retired section numbers, 820.45, Part 11
    eu-ivdr-mdr.md                 IVDR articles and annexes, amended transition dates
    iec-ich-imdrf.md               IEC 62304/62366/81001-5-1/61010, ICH, IMDRF, MDSAP
    ivd-and-lab-standards.md       labelling, performance, traceability, stability, ISO 15189
    regulatory-currency.md         current editions, with confidence and a verification date
    sop-quality-criteria.md        structure, normative language, consistency, non-findings
    output-format.md               the tables, the statuses, error vs recommendation
  assets/
    sop-type-map.json              33 SOP subjects -> clauses, standards, guidance, watch_for
    requirements/
      iso13485-2016.json           72 requirements, clauses 4-8
      iso14971-2019.json           22 requirements, clauses 4-10
      qmsr-21cfr820.json           11 requirements, incl. Parts 803/806/821/830/11
      ivdr-2017-746.json           15 requirements, Art. 10(8), 15, 78-84, Annexes I/II/III/XIII
      iec62304.json                16 requirements, clauses 4-9
      sop-structure.json           18 SOP quality criteria
  examples/
    make_fixture.py                a risk management SOP with 13 planted defects
    selftest.py                    asserts the whole pipeline (1505 assertions)
    expected-findings.md           the worked example review, and the format to follow
```

## Develop

Load the plugin without installing it:

```bash
claude --plugin-dir ./
```

```bash
claude plugin validate .
```

Run the self-test after changing any script or data file:

```bash
cd skills/sop-standards-review && python3 examples/selftest.py
```

It makes 1505 assertions. It checks the data files against each other (every
subject's clauses exist in the ISO 13485 set, every `sop_types` value is a real
subject, requirement ids are unique, keywords are usable), the extractor
(header revision, canonical parts, citations with editions, placeholders, vague
terms, normative counts, roles, forms, retention, topic ranking), the mapper
(subject confidence, market inference, conditional status, two-subject routing,
and that US/EU/device/laboratory contexts route differently), the screen
(planted gaps visible, a mention not read as compliance, evidence ordered by
specificity, generic single keywords never reading as evidence, out-of-subject
requirements set aside rather than dropped), and that the scripts refuse rather
than guess on bad input and never touch the source file.

```bash
cd skills/sop-standards-review && python3 examples/selftest.py --keep
```

keeps the generated files to look at.

The self-test checks the mechanics, not the judgement. It cannot tell you
whether a review reads well — only whether the evidence a good review needs is
still being surfaced.

Requires `python-docx`; PDF input also needs `pdfplumber`.

## Caveats

- **The clause paraphrases are not the standards.** ISO and IEC standards are copyrighted; the requirement files hold paraphrases written for review purposes. Read the clause in the controlled copy before acting on a finding.
- **`references/regulatory-currency.md` is a convenience aid, not a controlled standards register.** Every row carries a confidence mark and a verification date; the skill confirms a citation by web search before reporting it as superseded, and every edition finding ends with "confirm against the controlled standards list".
- **Some citations are deliberately marked "confirm".** The sub-paragraph letters inside 21 CFR 820.35 and 820.45, and the IVDR UDI, traceability, registration and classification article numbers, were not verified against eCFR and EUR-Lex in this build. The skill is told to say so rather than invent a letter.
- **The keyword screen is not a verdict.** `none` is where to look; `evidence` is a mention, not compliance. Half-met requirements look answered to any screen, which is why every row has to be read. `examples/expected-findings.md` shows six requirements where the screen and the verdict differ.
- The applicable set is proposed from the SOP's subject and the markets you give. Deciding which requirements apply to the product is a regulatory judgement, and it stays with the reviewer.
- Only ISO 13485, ISO 14971, the QMSR, the IVDR and IEC 62304 have machine-screened checklists. The other standards are judged by hand from the reference markdown, and the review says which route was used.
- The skill assists the reviewer. It does not replace the approval signature, and a clean review is not a statement of compliance.

## Related

| Skill | Question it answers |
|---|---|
| **`sop-standards-review`** (this one) | Does this SOP say what the standards and regulations require? |
| **`doc-revision-review`** (pillar-doc-review) | Does this document agree with itself — title versus header, revision versus revision history — and what changed between two revisions? |
| **`dcr-change-order-reviewer`** | What goes in the change order for this change? |
| **`label-spec-review`** | Does this label specification match its artwork and the ISO 15223-1 symbols? |

Use this one to assess an SOP against the standards; use `doc-revision-review`
when revising it.
