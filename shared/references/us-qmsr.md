# United States — the QMSR and the parts around it

## What changed, and the wording to flag

The **Quality Management System Regulation (QMSR)** final rule was published
2 February 2024 (89 FR 7496) and took effect **2 February 2026**. It
incorporates **ISO 13485:2016** by reference into 21 CFR Part 820, together
with Clause 3 of ISO 9000:2015 for definitions, and keeps a small number of
FDA-specific provisions. The pre-2026 subpart structure (820.20 through
820.198) is gone; most of those section numbers no longer exist.

Flag these without needing a web search — they are wording, not edition:

- "Quality System Regulation" or "QSR" used as the current title of Part 820.
- A citation to a retired section: `820.30` for design controls, `820.100` for CAPA, `820.198` for complaint files, `820.180` for records, `820.40` for document controls. In a 2026 SOP these point at nothing. The requirement now sits in the corresponding ISO 13485 clause (design controls → 7.3, CAPA → 8.5.2/8.5.3, complaints → 8.2.2 plus 820.35, records → 4.2.5 plus 820.35, document control → 4.2.4).
- "QSIT" as the inspection method. FDA retired the Quality System Inspection Technique when the QMSR took effect; inspections run under a compliance programme instead. **Confirm the programme number before citing one** — secondary sources give 7382.845 / 7382.850 and this build did not verify it.
- "ISO 13485 certification demonstrates Part 820 compliance." It does not; FDA said so in the preamble. A certificate is evidence, not conformity.

## The sections that still exist

| Section | What it does |
|---|---|
| 820.1 | Scope. |
| 820.3 | Definitions, deferring to ISO 13485 / ISO 9000 clause 3, with FD&C Act definitions taking precedence. |
| 820.7 | Incorporation by reference of ISO 13485:2016 and ISO 9000:2015 clause 3. |
| 820.10 | The QMS requirement itself, and the reminder that Parts 803, 806, 821 and 830 still apply. |
| 820.35 | Control of records — FDA additions on top of ISO 13485 4.2.5: content for **complaint** records, **servicing** records and **UDI** records. |
| 820.45 | **Device labeling and packaging controls** — FDA additions on top of ISO 13485 7.5.1. |

Other sections and Subparts C to O are reserved.

> **Citation precision.** The six section numbers above are consistent across
> sources. The **sub-paragraph letters** inside 820.35 and 820.45 were not
> verified against eCFR in this build. Cite the section; check the letter on
> eCFR before putting it in a finding; never write a letter you have not read.

## 820.45 is the one people miss

ISO 13485 7.5.1 j) asks for "defined operations for labelling and packaging"
and leaves it there. 820.45 adds, for the US: label integrity under expected
conditions, inspection of labelling for correct content (including expiration
date, control number, storage and handling instructions) **with the inspection
recorded**, labelling storage controlled so only current labelling is
available, labelling and packaging operations controlled against mix-up, and
the label and labelling used **recorded for each production unit, lot or
batch**.

So a labelling SOP that satisfies ISO 13485 can still fail Part 820. Where the
product is US-marketed, screen the labelling, packaging and production SOPs
against 820.45 specifically.

## The parts that sit alongside

| Part | Subject | Where it bites in an SOP |
|---|---|---|
| **21 CFR 803** | Medical Device Reporting | The reporting decision, the clocks, eMDR, the MDR event file and the written MDR procedures. ISO 13485 8.2.3 requires a procedure; Part 803 sets what it must contain. |
| **21 CFR 806** | Reports of corrections and removals | Which field actions are reported, and the records for those that are not. |
| **21 CFR 821** | Medical device tracking | Only for devices under a tracking order. |
| **21 CFR 830** | Unique device identification | Labeller duties, UDI format, direct marking, GUDID submission and its update on change. |
| **21 CFR 801 / 809.10** | Device and IVD labelling | Required label content, IVD-specific content, IUO and RUO labelling. |
| **21 CFR Part 11** | Electronic records and signatures | Only where records required by a predicate rule are kept or signed electronically and relied on in that form. |
| **21 CFR 50 / 56 / 812** | Informed consent, IRB, IDE | Clinical and performance study SOPs. |

### Part 803 — verified against the eCFR text, 2026-12-09

| Section | What it requires of a manufacturer |
|---|---|
| **803.17** | Written MDR procedures for (a)(1) timely and effective identification, communication and evaluation of events; (a)(2) a standardized review process for deciding reportability; (a)(3) timely transmission of complete reports; (b)(1) records of the information evaluated; (b)(2) all reports submitted; (b)(4) systems ensuring access to information for timely follow-up and **FDA inspection**. ((b)(3) concerns annual reports, which manufacturers do not submit.) |
| **803.50(a)** | Report **no later than 30 calendar days** after becoming aware of information that reasonably suggests a marketed device may have caused or contributed to a death or serious injury, or has malfunctioned and would be likely to cause or contribute to one if the malfunction recurred. |
| **803.50(b)(3)** | Investigate each event and evaluate its cause. Where a report is incomplete, **state why, and the steps taken to obtain the information**. |
| **803.53** | A 5-day report **no later than 5 work days** after becoming aware that **(a)** a reportable event necessitates remedial action to prevent an unreasonable risk of substantial harm to the public health — awareness may come from any information, **including trend analysis** — or **(b) FDA has made a written request**. After a written request, all subsequent events of the same nature involving substantially similar devices are 5-day reported for the period FDA specifies, without further request. |
| **803.56** | Supplemental or follow-up reports **within 30 calendar days** of receiving the new information; marked as supplemental, carrying the identification numbers of the report being updated, containing only new, changed or corrected information. |
| **803.18** | MDR event files holding the deliberations and decision-making for both reportable **and non-reportable** determinations, copies of all reports, and **copies of FDA's electronic acknowledgments**; authorized FDA employees may access, copy and verify them. Manufacturer retention: **2 years from the date of the event or the expected life of the device, whichever is greater**, continuing after the device is no longer distributed. |
| **803.20(c)(2)** | An event need not be reported where information would lead a **person qualified to make a medical judgment** (physicians, nurses, risk managers, biomedical engineers) reasonably to conclude the device did not cause or contribute, or that a malfunction would not be likely to; the information that person used must be kept in the MDR event file. |
| **803.12(a)** | Initial and supplemental reports are submitted **electronically**. |
| **803.58** | Foreign manufacturers' US agents — **stayed indefinitely**; do not cite it as in force. |

The two gaps found most often against this table: the **FDA written request** 5-day trigger is missing (SOPs list only remedial action), and supplemental reports have **no 30-day clock**.

**Never state a reporting clock from memory.** The 30-day and 5-day MDR
timeframes, the 806 window and the IVDR timeframes are the single most
error-prone numbers in a QMS SOP, and they are also the easiest for an SOP
author to get right once told. Confirm against the current text, then report.
If you cannot confirm, say so and put it under Not checked.

## Part 11, said carefully

Part 11 applies only when the company relies on electronic records or
signatures in place of paper for records a predicate rule requires. Two
findings are worth making, and a third is not:

- **Worth making:** the SOP keeps its records electronically, relies on them, and says nothing about audit trails, access control, accurate and complete copies, or signature manifestation.
- **Worth making:** the SOP claims Part 11 compliance for a system the company has not validated (ties back to ISO 13485 4.1.6).
- **Not worth making:** a paper-based SOP that does not mention Part 11. Silence is correct there.

FDA's "Computer Software Assurance" guidance supports a risk-based, less
document-heavy approach for production and quality-system software. Cite it as
guidance where an SOP is drowning in IQ/OQ/PQ paperwork for low-risk tools, as
a recommendation, never as a requirement.
