# Standards and regulatory currency

> **This is a convenience aid, not a controlled standards register.** It was
> assembled from public sources on the dates in the Verified column, it is not
> maintained automatically, and it will drift.
>
> **How to use it.** Look up a citation found in the SOP. If this file says the
> cited edition is superseded, **confirm by web search before reporting it**,
> then report it with the words "confirm against the controlled standards
> list". If a search cannot confirm it, report **REVIEW**, not an error. Never
> invent an edition year, and never report a standard as superseded on the
> strength of this file alone.

Rows marked **2026-12-09** were verified for this skill.

**How to confirm a US citation from a cloud session:** the eCFR API returns the
current full text of a part, and needs a compression header —
`curl -sSL --compressed "https://www.ecfr.gov/api/versioner/v1/full/<YYYY-MM-DD>/title-21.xml?part=803"`.
The host has to be allowed by the session's network policy; some fetch tools
resolve DNS outside the proxy and fail even when `curl` succeeds. Rows marked
**2026-11-13** are carried forward from the `pillar-doc-review` register and
were not re-checked here.

## Confidence key

| Mark | Meaning |
|---|---|
| **High** | The publisher's own catalogue entry, an official register, or consistent agreement across authoritative sources. |
| **Medium** | Consistent secondary sources (certification bodies, standards resellers), no publisher page seen. |
| **Unverified** | Not checked in this build. **Do not flag a citation using this row** — look it up first. |

## Quality management and risk

| Standard | Current edition | Flag if the SOP cites | Notes | Confidence | Verified |
|---|---|---|---|---|---|
| ISO 13485 | **2016** | `:2003`, `:1996`, `EN ISO 13485:2012` | Confirmed by ISO/TC 210 systematic review 31 October 2025 (stage 90.93); no revision project; certification bodies report validity to about April 2030. ISO/TS 23485 is the guidance document. | High | 2026-12-09 |
| ISO 14971 | **2019**; in the EU **EN ISO 14971:2019/A11:2021** | `:2007`, `:2000` | A11:2021 is a CEN amendment (Annex Z, MDR/IVDR linkage), not an ISO amendment. Do not "correct" a plain ISO citation to A11 unless the document is used for EU conformity. | High | 2026-11-13 |
| ISO/TR 24971 | 2020 (guidance to ISO 14971) | — | Could not confirm whether a later edition exists. | Unverified | — |
| ISO 9001 | **2026** (6th edition, published 16 September 2026) | `:2015` | Three-year transition from publication, so 2015 certificates run to about September 2029. A `:2015` citation is not automatically wrong but should be scheduled for update. | High | 2026-11-13 |
| ISO/TR 20416 | 2020 (post-market surveillance for manufacturers) | — | — | Unverified | — |
| ISO 19011 | 2018 (auditing management systems) | `:2011` | — | Medium | 2026-11-13 |

## US regulation

| Citation | Current position | Flag if the SOP cites | Notes | Confidence | Verified |
|---|---|---|---|---|---|
| 21 CFR Part 820 | **Quality Management System Regulation (QMSR)**, effective **2 February 2026** | "Quality System Regulation" / "QSR" as the title; retired sections 820.30, 820.40, 820.100, 820.180, 820.198 and the rest of the old subpart structure | Final rule published 2 February 2024 (89 FR 7496). Incorporates ISO 13485:2016 and ISO 9000:2015 clause 3 by reference. Active sections: 820.1, 820.3, 820.7, 820.10, 820.35, 820.45; others reserved. **Sub-paragraph letters inside 820.35 and 820.45 not verified against eCFR — check before citing one.** | High (sections, date, incorporation); Medium (internal lettering) | 2026-12-09 |
| QSIT | Retired with the QMSR | "QSIT" as the current inspection method | Inspections follow a compliance programme instead; secondary sources give 7382.845 / 7382.850. **Confirm the programme number before citing it.** | Medium | 2026-11-13 |
| 21 CFR 803 | Current (79 FR 8846, 2014, as amended) | — | Content of 803.12, 803.17, 803.18, 803.20(c), 803.50, 803.53 and 803.56 verified against the eCFR full text; summarised in `us-qmsr.md`. 803.58 is stayed indefinitely. | High | 2026-12-09 |
| 21 CFR 806, 821, 830 | Current | — | Still apply alongside the QMSR; 820.10 says so. Individual section content **unverified** — check eCFR. | Unverified | — |
| 21 CFR 11 | Current | — | **Unverified.** | Unverified | — |
| 21 CFR 809.10 | Current (IVD labelling) | — | **Unverified**; the February 2026 technical amendments touched neighbouring parts. | Unverified | — |

## EU regulation

| Citation | Current position | Flag if the SOP cites | Notes | Confidence | Verified |
|---|---|---|---|---|---|
| IVDR — Regulation (EU) 2017/746 | In force, **amended by Regulation (EU) 2024/1860** (published 9 July 2024) | `98/79/EC` / IVDD as governing legislation; the original May 2025 / 2026 / 2027 transition dates | Legacy-device transition: class D 31 December 2027, class C 31 December 2028, class B and sterile class A 31 December 2029; non-sterile class A no extension. **Conditional** on a notified body application and signed agreement by set dates and an Art. 10(8) QMS by 26 May 2025. | High | 2026-11-13 |
| IVDR article numbering | Art. 10(8) QMS; Art. 15 PRRC; Art. 56 + Annex XIII performance evaluation; Art. 78-81 PMS system/plan/report/PSUR; Art. 82-85 vigilance; Art. 87 electronic system | — | Confirmed for the articles listed. **UDI, traceability, registration and classification article numbers were not confirmed** — check EUR-Lex. | High (listed articles) | 2026-12-09 |
| MDR — Regulation (EU) 2017/745 | In force | `93/42/EEC` / MDD as governing legislation | Applies instead of IVDR for non-IVD devices; article numbers differ. | Medium | 2026-11-13 |

## Software, usability and security

| Standard | Current edition | Flag if the SOP cites | Notes | Confidence | Verified |
|---|---|---|---|---|---|
| IEC 62304 | **2006 + AMD1:2015** | `2006` with no amendment where the amendment matters; **Edition 2 cited as a requirement** | Edition 2 is still in draft. A second committee draft circulated in 2026 with comments due 27 November 2026 and an IEC forecast publication around 26 October 2028; one source reported an FDIS stage in May 2026 with publication in late 2026/early 2027. **Sources conflict — check the IEC project page before citing any date.** | High (Ed. 1 current); Low (Ed. 2 timing) | 2026-12-09 |
| IEC 62366-1 | **2015 + AMD1:2020** | `IEC 62366:2007`; `62366-1:2015` with no amendment | AMD1 requires primary operating functions to be identified and used as an input. US adoption: `ANSI/AAMI/IEC 62366-1:2015(R2021)+AMD1:2020`. | High | 2026-11-13 |
| IEC 81001-5-1, IEC 82304-1 | In force | — | Editions **unverified**. | Unverified | — |

## Pharma-side guidelines

| Guideline | Current position | Flag if the SOP cites | Notes | Confidence | Verified |
|---|---|---|---|---|---|
| ICH Q9(R1) | Step 4 **18 January 2023**; EMA CHMP adopted 26 January 2023, effective 26 July 2023 | `ICH Q9` (2005) as current where the revision matters | Only typographical corrections since adoption (26 January 2023, 15 January 2025). Not a device requirement — supplementary. | High | 2026-12-09 |
| ICH E6(R3) | Principles and Annex 1 effective **23 July 2025**; Annex 2 Step 4 June 2026, in effect **15 January 2027** | `E6(R2)` described as current | Regional implementation dates differ — confirm for the region the SOP covers. | High | 2026-12-09 |

## IVD-specific

| Standard | Current edition | Flag if the SOP cites | Notes | Confidence | Verified |
|---|---|---|---|---|---|
| ISO 15189 | **2022** (4th edition, December 2022) | `:2012`, `:2007` | ILAC transition deadline for accredited laboratories was December 2025. `EN ISO 15189:2022/A11:2023` for EU use. | High | 2026-11-13 |
| ISO 18113-1 | **2022** (2nd edition, 6 October 2022) | `:2009` | Supersedes 2009. `EN ISO 18113-1:2024` adopts the 2022 text. Cite Part 1 **and** the part for the product type. | High | 2026-12-09 |
| ISO 17511 | **2020** | `:2003` | — | Medium | 2026-11-13 |
| ISO 20916 | **2019** | — | `EN ISO 20916:2024` adopts the 2019 text; both describe the same requirements. | High | 2026-11-13 |
| ISO 23640 | **2011**, still listed as current (last reviewed 2018) | — | **A revision is in progress** at draft (DIS) stage and will replace the 2011 edition. Do not report `:2011` as outdated; do note the revision where the SOP depends on it. | Medium | 2026-12-09 |
| ISO 15223-1 | **2021 (Ed. 4) + Amd 1:2025** | `:2016`, `:2012`; or `:2021` with no mention of Amd 1 where the authorised-representative symbol is used | EN ISO 15223-1:2021/A1:2025 approved by CEN 2024-09-16. | High | 2026-11-13 |
| ISO 20417 | — | — | **Unverified.** | Unverified | — |
| ISO 18113 parts 2-5, ISO 14644 series, ISO 11737-2, ISO 13408 series | — | — | **Unverified.** Confirm before flagging. | Unverified | — |

## Clinical investigation, biocompatibility, sterilization and packaging

| Standard | Current edition | Flag if the SOP cites | Notes | Confidence | Verified |
|---|---|---|---|---|---|
| ISO 14155 | **2026** (4th edition, published 23 March 2026) | `:2020`, `:2011` | Replaces the 2020 edition. Regional recognition and transition periods were not confirmed: a study started under `:2020` is not thereby non-compliant. | High | 2026-12-10 |
| ISO 10993-1 | **2025** (6th edition, November 2025) | `:2009`, `:2003` | Replaces `:2018`. **Regulator recognition of the 2025 edition was not confirmed**; do not report `:2018` as an error without checking what the company's regulators recognise. | High (publication); Unverified (recognition) | 2026-12-10 |
| ISO 10993 other parts (-5, -7, -10, -11, -17, -18, -23) | — | — | **Unverified.** | Unverified | — |
| ISO 11137-1 | **2025** (2nd edition, April 2025) | `:2006` | Parts 2 and 3 unverified. | High | 2026-12-10 |
| ISO 17665 | **2024** (March 2024) | `ISO 17665-1:2006`, `ISO/TS 17665-2`, `ISO/TS 17665-3` | One standard now replaces Part 1 and the two technical specifications. | High | 2026-12-10 |
| ISO 11135 | 2014 | — | An amendment (Amd 1:2018) is reported; its status was **not confirmed**. | Unverified | — |
| ISO 11607-1 | **2019 + Amd 1:2023** | `:2006` | Part 2 carries a parallel amendment, not separately verified. | High (Part 1) | 2026-12-10 |
| ISO 11737-1 | 2018 | — | Amendment status unverified. | Unverified | — |
| ISO 17664-1 / -2 | 2021 | `ISO 17664:2017` | Editions unverified. | Unverified | — |
| IEC 60601-1, IEC 60601-1-2, IEC 61010-1 | — | — | Editions and amendments **unverified**. | Unverified | — |

## FDA guidance that SOPs cite

| Guidance | Current position | Notes | Confidence | Verified |
|---|---|---|---|---|
| Computer Software Assurance for Production and Quality Management System Software | Final; current version dated **3 February 2026**, superseding the 24 September 2025 version | Supersedes Section 6 of "General Principles of Software Validation". For software used in production and the QMS, not device software. | High | 2026-12-10 |
| Cybersecurity in Medical Devices: Quality Management System Considerations and Content of Premarket Submissions | Final; current version dated **February 2026**, superseding the 27 June 2025 version | Covers the section 524B (cyber device) content. | High | 2026-12-10 |

## MDSAP and guidance

| Item | Position | Confidence | Verified |
|---|---|---|---|
| MDSAP audit approach | **MDSAP AU P0002.011**, dated 3 August 2026, superseding P0002.010 of 6 February 2026. P0002.010 merged the former Audit Model and Process Companion and removed legacy QSR references. | Medium | 2026-12-09 |
| IMDRF / MDCG / GHTF documents | Numbered documents that are superseded and renumbered regularly. Confirm the number and edition before citing one. | Unverified | — |

## Wording to flag without a search

These are wording problems, not edition problems, and need no lookup:

- "Quality System Regulation" or "QSR" as the current title of 21 CFR Part 820.
- A retired Part 820 section number (820.30, 820.100, 820.198 …) in a document dated after 2 February 2026.
- "QSIT" as the current FDA inspection method.
- "IVD Directive", "IVDD", `98/79/EC`, "MDD" or `93/42/EEC` as the applicable EU legislation.
- "ISO 13485 certification demonstrates compliance with 21 CFR Part 820."
- A standard cited with **no edition year** where the purpose requires a specific edition (verification protocols, declarations of conformity, GSPR checklists).
- The **same standard cited with two different years** in two sections of the same SOP. That is an internal conflict and needs no external lookup.
- "FDA cleared" or "CE marked" stated for a product the SOP elsewhere calls IUO or RUO.
- A reporting clock stated with no regulation cited next to it.
