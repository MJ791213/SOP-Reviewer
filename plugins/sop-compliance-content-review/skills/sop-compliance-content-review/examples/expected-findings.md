# Worked example — the fixture SOP reviewed

`make_fixture.py` builds **QSP-0042 Risk Management Procedure, Rev. 3** with
thirteen planted defects. This is what the review of it should look like: the
format to follow, and the baseline `selftest.py` enforces for the evidence the
scripts have to surface.

The context passed to the mapper was `--markets us`, with the device types
left at the default (`all`: the SOP is reviewed as a generic procedure).

---

## The review

QSP-0042 *Risk Management Procedure*, Rev. 3, effective 2025-12-01, reviewed as
a **Risk Management** SOP — the subject was identified from the SOP's own text
with high confidence (35.2 keyword score, next candidate 5.8). I applied
ISO 13485:2016 as the backbone, ISO 14971:2019 as the subject standard, and
21 CFR Part 820 (QMSR) because the SOP is US-facing and cites Part 820. **The
EU market was not confirmed**, so IVDR and MDR were not applied; if this SOP
covers EU product, the review needs repeating with them in scope. No device
types were given, so I judged the SOP as a generic procedure against all
eight; its own scope limits it to IVD products, which is the first thing the
device-type table reports. I did not have the quality manual, the
controlled standards list, Attachment 1 (the risk acceptability matrix),
Attachment 2 (the hazard prompt list), or QSP-0011, so some of what follows may
be covered in those documents rather than missing.

### Applicability

| Standard / regulation | Applied because | Status |
|---|---|---|
| ISO 13485:2016 | Backbone for every SOP; clauses 4.1.2, 4.2.3-4.2.5, 6.2, 7.1, 7.3.3, 7.3.4, 8.2.1, 8.5.1 for this subject | Applied |
| ISO 14971:2019 | The subject is risk management | Applied (all of clauses 4-10) |
| 21 CFR Part 820 (QMSR) | US market; the SOP cites Part 820 | Applied (820.1, 820.3, 820.7, 820.10) |
| ISO/TR 24971:2020 | Guidance to ISO 14971 | Cited as guidance, not as a requirement |
| IVDR 2017/746, MDR 2017/745 | EU market not confirmed | Not applied — confirm |
| Device types: all eight | No device types were given; reviewed as a generic procedure | Applied — see Device-type coverage |
| 21 CFR Part 11 | Not confirmed whether the risk management file is electronic | Not applied — confirm |
| 820.35 / 820.45 / Parts 803, 806, 821, 830 | Belong to complaint, labelling, reporting and UDI procedures | Not applied — out of subject |
| EN ISO 14971:2019/A11:2021 | Only needed if the file supports EU conformity | Not applied — confirm |

### Clause coverage

| Requirement | What it requires | Where in the SOP | Status | Gap |
|---|---|---|---|---|
| ISO 14971:2019 §4.4 | Risk management activities planned, with the plan in the risk management file; the plan states the criteria for risk acceptability, including the criteria for accepting a risk when probability cannot be estimated, and the method and criteria for evaluating overall residual risk | §5.1 | **Conflict** | §5.1 makes the plan optional: "may be prepared at the discretion of the Project Manager". A plan is required for every device. The plan contents listed also omit the criteria for acceptability where probability cannot be estimated, the method and criteria for overall residual risk, and the verification activities. |
| ISO 14971:2019 §5.4 | Hazards identified in normal **and** fault conditions, with the sequences of events leading to a hazardous situation | §5.2 | **Conflict** | Written as "Hazards *should* be identified for normal and fault conditions". Identification is mandatory; "should" makes it optional. Also no requirement to identify the sequences or combinations of events. |
| ISO 14971:2019 §7.1 | Risk control options considered in order: inherently safe design and manufacture, then protective measures, then information for safety | §5.4 | **Not addressed** | §5.4 requires the team to "select and implement risk control measures" with no order of priority. Add the three options in the required order, and require the choice to be recorded. |
| ISO 14971:2019 §7.2 | The implementation of each risk control **and its effectiveness** are both verified and recorded | §5.4 | **Partial** | §5.4 verifies implementation only. Add a second, separate verification that each control is effective in reducing the risk, with its own record. |
| ISO 14971:2019 §7.5 | The risk controls themselves reviewed for new hazards and for effects on previously estimated risks | not present | **Not addressed** | Add a step after §5.4. |
| ISO 14971:2019 §7.6 | A recorded completeness check that every identified hazardous situation has been dealt with | not present | **Not addressed** | Add to §5.5 or §5.6. |
| ISO 14971:2019 §7.4 | Benefit-risk analysis, on gathered data and literature, where a residual risk is unacceptable and further control is not practicable | §5.5 | **Not addressed** | §5.5 requires "further risk control measures" and stops, leaving no route when further control is impracticable. |
| ISO 14971:2019 §8 | Overall residual risk evaluated by the method and criteria in the plan; significant residual risks disclosed to users | not present | **Not addressed** | The SOP evaluates residual risk per hazardous situation (§5.5) only. Add the overall evaluation, its method and criteria to §5.1, and the user disclosure to §5.6. |
| ISO 14971:2019 §9 | Risk management review before commercial release, concluding that the plan was implemented, that overall residual risk is acceptable, and that methods are in place to collect production and post-production information | §5.6 | **Partial** | §5.6 requires the report before release but none of the three conclusions. |
| ISO 14971:2019 §10.1-10.3 | An active system to collect production and post-production information from the six named sources, reviewed for relevance to safety and fed back into the risk management file | not present | **Not addressed** | Nothing in the SOP covers post-production. This also leaves ISO 13485 8.2.1 unmet: feedback has no route into risk management. |
| ISO 14971:2019 §4.2 | A documented policy for establishing the criteria for risk acceptability, accounting for applicable regulations and relevant standards, the state of the art and known stakeholder concerns | §5.1 | **Partial** | The criteria are "the risk acceptability matrix in Attachment 1" with no policy behind them. Attachment 1 was not provided; if the policy is there, say so in §5.1. |
| ISO 13485:2016 §8.2.1 | A documented feedback process, with feedback as an input to risk management | not present | **Not addressed** | Mirrors ISO 14971 §10. Either add it or reference the feedback procedure explicitly. |
| ISO 13485:2016 §4.2.5 | Retention at least the lifetime of the device as defined by the organization, and not less than 2 years from release, or longer where regulations require | §6.0 | **Partial** | The retention period is "TBD years". |
| ISO 13485:2016 §6.2 | Competence established, training provided, and the **effectiveness** of the training evaluated proportionate to risk | §4.0 | **Partial** | §4.0 requires personnel to be trained on the procedure. ISO 14971 §4.3 additionally requires competence in the device, the technologies or the risk management techniques, and records of it; neither the competence basis nor any effectiveness check is required. |

### Device-type coverage

| Device type | Status | What a company of this type would be missing |
|---|---|---|
| IVD | Not covered in the text read | §5.2 identifies hazards "for normal and fault conditions" from a prompt list. Nothing requires indirect harm from an incorrect, delayed or missing result to be considered, or risk to the operator from specimens and reagents. Attachment 2 was not provided and may hold both. |
| Active / electrical, Software, Patient contact, Reusable | Excluded | §2.0 limits the SOP to "all IVD products". A company making any other device cannot adopt it as written. For these types the SOP would also lack: energy hazards, single-fault conditions and essential performance; the treatment of software failure and of security risks; biological hazards; cross-contamination and degradation from reprocessing. |
| Sterile, Implantable, Combination | Not relevant | Risk management owes these types nothing beyond the core process (and §2.0 excludes them). |

### Errors

| Section | Error |
|---|---|
| §5.1 | The risk management plan is optional: "A risk management plan **may** be prepared at the discretion of the Project Manager". ISO 14971:2019 clause 4.4 requires the risk management activities to be planned and the plan to be part of the risk management file for every device. Make the plan mandatory and name its required contents. |
| §5.2 | Hazard identification is written as a recommendation: "Hazards **should** be identified for normal and fault conditions". ISO 14971:2019 clause 5.4 makes it mandatory. Change to "shall", and add the identification of the sequences or combinations of events that lead to a hazardous situation. |
| §5.4 | No risk control option hierarchy. ISO 14971:2019 clause 7.1 requires the options to be considered in the order inherently safe design and manufacture, protective measures, then information for safety. As written, a warning in the IFU is an equal first choice. Add the order and require the selection rationale to be recorded. |
| §5.4 | Only the **implementation** of each risk control is verified. ISO 14971:2019 clause 7.2 requires the effectiveness of each control to be verified as well, as a separate activity with its own record. Add it. |
| Document-wide | No evaluation of overall residual risk. ISO 14971:2019 clause 8 requires it to be evaluated using a method and criteria stated in the risk management plan, and significant residual risks to be disclosed to users in the accompanying documentation. Add the method and criteria to §5.1, the evaluation to §5.5 and the disclosure to §5.6. |
| Document-wide | No production and post-production activities. ISO 14971:2019 clauses 10.1 to 10.3 require an active system to collect information from production, users, installers and servicers, the supply chain, publicly available sources and the state of the art, to review it for relevance to safety, and to feed it back into the risk management file. This also leaves ISO 13485:2016 clause 8.2.1 unmet, which requires feedback to be an input to risk management. Add a section, with the trigger and the owner for the review. |
| Document-wide | No review of the risks arising from the risk control measures themselves (ISO 14971:2019 clause 7.5) and no completeness check that all identified hazardous situations have been addressed (clause 7.6). Add both. |
| §5.5 | No benefit-risk analysis route. ISO 14971:2019 clause 7.4 requires one where a residual risk is not acceptable and further risk control is not practicable, based on gathered and reviewed data and literature on the medical benefit. As written the SOP has no path forward in that case. |
| §4.0 and §5.2 | Conflicting approval authority for the risk analysis: §4.0 says "The Regulatory Affairs Director shall approve the risk analysis"; §5.2 says "The completed risk analysis shall be approved by the Quality Assurance Manager". Both are written as requirements. Decide which role approves and align both sections. |
| §6.0 | The retention period is a placeholder: "retained … for a period of **TBD** years". A released revision cannot carry a placeholder, and ISO 13485:2016 clause 4.2.5 requires retention of at least the lifetime of the device as defined by the organization, and not less than 2 years from release of the device. State the period, or reference QSP-0004 and remove the number. |
| §7.0 | **ISO 14971:2007** is cited. The current edition is ISO 14971:2019; for EU conformity use EN ISO 14971:2019/A11:2021. The 2019 edition changed the requirements this SOP implements (clause 7.2 effectiveness verification, clause 8 overall residual risk, clause 10 production and post-production), so the citation and the body are both out of date. Confirm against the controlled standards list. |
| §7.0 | **ISO 13485:2003** is cited. The current edition is ISO 13485:2016. Confirm against the controlled standards list. |
| §7.0 | **"21 CFR Part 820 Quality System Regulation (QSR)"** — Part 820 has been the Quality Management System Regulation (QMSR) since 2 February 2026, and it now incorporates ISO 13485:2016 by reference. Retitle the reference, and check that nothing else in the QMS relies on the retired section numbers. Confirm against the controlled standards list. |
| §5.4 | "Risks shall be reviewed **periodically** by the project team" — no interval, no trigger and no record. As written the requirement cannot be audited or complied with. State the interval or the triggering event, and the record. |

### Recommendations

| Section | Recommendation |
|---|---|
| §1.0, §2.0 | The purpose and scope limit the procedure to IVD products. If it is meant as a generic risk management procedure, widen the scope to "all medical devices, including in vitro diagnostic medical devices" and add the conditional clauses under Proposed wording. If it is meant for an IVD company only, leave the scope and add the IVD clause. |
| §5.2 | For IVDs, require the risk analysis to consider indirect harm from an incorrect, delayed or missing result (false positive, false negative, misinterpretation) and risk to the operator from specimens and reagents. Not raised as an error because Attachment 2, the hazard prompt list, was not provided and may already require it. ISO/TR 24971:2020 carries IVD-specific guidance (confirm the annex before citing it). |
| §5.1 | State the risk management plan's required contents as a list matching ISO 14971:2019 clause 4.4, so a plan can be checked against the SOP rather than against the standard. |
| §3.0 | Add definitions for *hazardous situation*, *risk control*, *benefit-risk analysis*, *reasonably foreseeable misuse* and *state of the art*. The procedure uses the concepts without defining them, and the first two are used inconsistently. |
| §5.2 | Require reasonably foreseeable **misuse** to be documented alongside intended use (ISO 14971:2019 clause 5.2), and add the identification of characteristics related to safety (clause 5.3). ISO/TR 24971:2020 Annex A has a question set that can be referenced rather than reproduced. |
| §6.0 | List the records in a table with the form number, the owner, the location and the retention period. The present prose list leaves the plan with no form number and no location. |
| §7.0 | Cite each standard with its edition, and add ISO/TR 24971:2020 as the guidance applied. |
| Document-wide | Add a clause traceability column or appendix mapping each section to the ISO 14971 clause it implements. It makes the next gap review, and a notified body's, considerably shorter. |
| §4.0 | Name the roles consistently; "Project Manager", "project team" and "Regulatory Affairs Director" each appear with different scopes of authority. |
| §5.6 | Have the risk management report state explicitly the three conclusions ISO 14971:2019 clause 9 requires, as headed sections, so the review record is self-evidencing. |

### Proposed wording

**§5.1 — the plan is mandatory** (ISO 14971:2019 clause 4.4)
Replace the first sentence with:
> A risk management plan shall be prepared for each device and maintained in
> the risk management file.

**§5.2 — hazard identification** (ISO 14971:2019 clause 5.4)
Replace "Hazards should be identified" with:
> Hazards and hazardous situations shall be identified for normal and fault
> conditions, together with the reasonably foreseeable sequences or
> combinations of events that can lead to each hazardous situation,

**§5.4 — risk control options** (ISO 14971:2019 clause 7.1)
Add after the first sentence:
> Risk control options shall be considered in the following order of
> priority: (a) inherently safe design and manufacture; (b) protective
> measures in the device or in the manufacturing process; (c) information for
> safety and, where appropriate, training of users. The rationale for the
> option selected shall be recorded.

**§5.4 — effectiveness of risk controls** (ISO 14971:2019 clause 7.2)
Add after the second sentence:
> The effectiveness of each risk control measure in reducing the risk shall
> also be verified and the result recorded in the risk management file.

**§5.4 — review interval** (undefined qualifier)
Replace "Risks shall be reviewed periodically by the project team." with:
> The risk management file shall be reviewed at [TBD – company to define:
> interval], and whenever production or post-production information, a design
> change or a complaint trend indicates that a risk estimate may no longer be
> valid. The review shall be recorded on [Form].

**§6.0 — retention** (ISO 13485:2016 clause 4.2.5)
Replace "for a period of TBD years" with:
> for the period defined in QSP-0004, which shall be not less than the
> lifetime of the device as defined by [Company] and not less than two years
> from the release of the device.

**§5.2 — additional requirements by device type** (only if the scope is widened)
Add as new paragraphs:
> For in vitro diagnostic medical devices, the risk analysis shall include
> harm that results indirectly from an incorrect, delayed or missing result,
> and risks to the operator from specimens and reagents.
>
> Where the device is electrically powered, the risk analysis shall include
> energy hazards and single-fault conditions, and shall identify the essential
> performance of the device.
>
> Where the device is or includes software, a failure of the software shall be
> assumed to occur when estimating risk, and risks arising from security
> vulnerabilities that could affect safety shall be included.
>
> Where the device, or any part of it, contacts the patient or user,
> biological hazards shall be evaluated in accordance with [Biological
> Evaluation Procedure].
>
> Where the device is intended to be reprocessed and reused, the risk analysis
> shall include cross-contamination and degradation from repeated processing.

The clause 8 (overall residual risk), clause 7.4 (benefit-risk), clauses 7.5
and 7.6, clause 9 and clause 10 gaps each need a new step or section whose
content depends on how [Company] runs design reviews and post-market
surveillance. No wording is proposed until that is decided; the Errors table
says what each has to contain.

### Not checked

- **Attachment 1** (the risk acceptability matrix and the severity and probability scales) and **Attachment 2** (the hazard prompt list) were not provided. The findings on criteria for risk acceptability (clauses 4.2, 4.4, 6) are therefore partial: the criteria may be adequate in Attachment 1 and simply not summarised in §5.1.
- **IVDR 2017/746 and MDR 2017/745** were not applied because the EU market was not confirmed. If the product is EU-marketed, re-review against Annex I Chapter I and, for IVDs, the link between risk management and performance evaluation.
- **21 CFR Part 11** was not applied: it is not known whether the risk management file is maintained electronically and relied on in that form.
- The **current editions** in the citation findings come from this skill's currency register and a search at the time of review. Confirm each against the company's controlled standards list before acting.
- **QSP-0011** (Design and Development Control) and **QSP-0004** (Control of Records) were referenced but not provided, so the handover of risk management outputs into design inputs (ISO 13485 7.3.3 e) and the retention rule could not be verified.
- **The file name, page header, footer and revision history** are not part of this review. Run `sop-qa-review` on the controlled file before release.

These are findings and proposals for the author, not approved content. Every
clause, edition and retention period above needs confirming against the
controlled copy of the standard and the company's controlled standards list
before the SOP is revised.

---

## What the screen said, and what the review concluded

The point of the worked example. The screen is where to look; the verdict comes
from reading.

| Requirement | Screen | Verdict | Why they differ |
|---|---|---|---|
| ISO 14971 §7.2 verification | `evidence` | **Partial** | The screen matched "the implementation of each risk control measure shall be verified". The sentence addresses the clause and satisfies half of it. A review that trusted the screen would have reported it Met. |
| ISO 14971 §4.4 plan | `evidence` | **Conflict** | Plenty of plan language — and the plan is optional. Evidence of a subject is not evidence of a requirement. |
| ISO 14971 §8 overall residual risk | `weak` | **Not addressed** | The SOP's phrase "criteria for risk acceptability" matched a keyword belonging to a neighbouring requirement. Nothing in the SOP evaluates overall residual risk. |
| ISO 14971 §10.1-10.3 | `none` | **Not addressed** | Here the screen and the verdict agree; the clause is simply absent. |
| ISO 13485 §6.2 training | `weak` | **Partial** | §4.0 requires personnel to be trained; nothing evaluates the effectiveness of the training. |
| 21 CFR 820.7 | `none` | **not a finding** | The SOP has no reason to discuss incorporation by reference. A `none` that is not a gap — report nothing. |

Six requirements, six different relationships between the screen and the truth.
Never report a screen result as a verdict.
