# Which standards apply to this SOP

The review's first decision is not "is this SOP any good" but **"what is this
SOP for, and therefore what is it measured against."** Get that wrong and every
finding after it is wrong.

## The rule

| Layer | What applies | When |
|---|---|---|
| Backbone | **ISO 13485:2016** | Always. Every controlled SOP in a device or IVD QMS lives under it. |
| Always-on clauses | 4.2.3, 4.2.4, 4.2.5, 6.2 | Every SOP: it is a controlled document, it creates records, it needs competent people. |
| Subject clauses | the ISO 13485 clauses for the SOP's subject | From `assets/sop-type-map.json`. |
| Subject standard | ISO 14971, IEC 62304, IEC 62366-1, ISO 20916 … | Only where the subject calls for it. A risk management SOP is measured against ISO 14971; a calibration SOP is not. |
| Device-type requirements | What the subject owes each kind of device: IVD, active, software, patient contact, sterile, implantable, reusable, combination | A generic SOP: all of them. A company's own SOP: the types it makes. See `device-types.md`. |
| Market regulation | QMSR (21 CFR 820 + Parts 803/806/821/830/11/4), IVDR, MDR, and others | Only for the markets the product is on. A generic SOP is drafted for the US and the EU unless the user says otherwise. |
| Audit model | MDSAP | Only where the site is in the programme. MDSAP adds national requirements, not new QMS clauses. |
| Guidance | ISO/TR 24971, ICH Q9(R1), IMDRF, MDCG, CLSI, GHTF | Never as a requirement. Cite as what good practice looks like. |

## Confirm, do not assume

Five things change the answer and none can be read reliably from the SOP:

1. **The subject.** `extract.json` → `topic_signals` ranks it from keywords. `map_standards.py` reports its confidence as `high`, `low` or `ambiguous`. On anything but `high`, say what you concluded and ask, or re-run with `--type`.
2. **The markets.** An SOP that cites 21 CFR is probably US-facing; an SOP that cites nothing is not an SOP with no markets. Ask, and pass `--markets`.
3. **Device or IVD.** It decides IVDR versus MDR, and whether the IVD-specific standards apply at all. A generic SOP has to serve both.
4. **The device types.** `--device-types` defaults to `all`, which is right for a generic SOP. When the user names what the company makes, pass those.
5. **Electronic records.** Part 11 and Annex 11 apply only where the records are electronic and the company relies on them in that form.

State each as given or as assumed in the review's first line. An assumption
stated is a reviewable assumption; an assumption buried is a defect in the
review.

## Multi-subject SOPs

Many real SOPs cover two subjects: "Complaint Handling and Vigilance
Reporting", "Document and Records Control", "Nonconforming Product and CAPA".
Screen against **both** subject sets — pass `--type` twice. Do not force one
label onto a document that covers two processes; a gap in the second subject is
the one nobody has looked at.

The opposite case matters too: an SOP that *mentions* risk management is not a
risk management SOP. Measure the mention against the clause it implements
(usually ISO 13485 7.1 or 8.2.1), not against the whole of ISO 14971.

## What the subject map holds

`assets/sop-type-map.json` has 33 subjects. Each carries:

- `keywords` — what the classifier looks for;
- `iso13485_clauses` — the backbone clauses for that subject;
- `requirement_sets` — the machine-screened sets (`iso14971-2019`, `iec62304`, `sop-structure`);
- `guidance` — the non-mandatory documents worth naming;
- `watch_for` — the defect that subject is known for. **Read it. It is the highest-value line in the file** and it is written from what actually gets found in these documents.

List them with:

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/map_standards.py" --list-types
```

## Subjects and their extra standards, at a glance

| Subject | Beyond ISO 13485 |
|---|---|
| Risk management | ISO 14971:2019 (+ISO/TR 24971), ICH Q9(R1) for process risk, EN ISO 14971/A11:2021 for EU |
| Design and development | ISO 14971, IEC 62304, IEC 62366-1, IVDR Annexes I/II/XIII, ISO 20916 |
| Software life cycle | IEC 62304:2006/AMD1:2015, IEC 81001-5-1, IEC 82304-1, IMDRF SaMD |
| Usability | IEC 62366-1:2015/AMD1:2020, FDA human factors guidance |
| Computer system / QMS software | ISO 13485 4.1.6, 21 CFR Part 11, EU GMP Annex 11, FDA CSA guidance, GAMP 5 |
| Cybersecurity | IEC 81001-5-1, IMDRF N60/N70, FDA premarket cybersecurity, MDCG 2019-16 |
| Complaints, vigilance, PMS | 21 CFR 803/806, IVDR Art. 78-84 and Annex III, ISO/TR 20416, IMDRF AE terminology |
| Labeling and UDI | ISO 15223-1:2021+A1:2025, ISO 18113 series, ISO 20417, 21 CFR 801/809.10/830, IVDR Annex I Ch. III |
| Method / assay validation | CLSI (EP05, EP06, EP07, EP09, EP17, EP25, EP28), ISO 17511, IVDR Annex I 9 and Annex XIII |
| Stability | ISO 23640, CLSI EP25, IVDR Annex I 10 |
| Clinical performance study | ISO 20916:2019, ISO 14155:2026, IVDR Art. 57-77 + Annex XIII/XIV, ICH E6(R3), 21 CFR 50/56/812 |
| Sterilization | ISO 11135, ISO 11137 series, ISO 17665, ISO 11737, ISO 11607 |
| Process validation | GHTF/SG3/N99-10, the sterilization family where applicable |
| Internal audit | ISO 19011:2018, MDSAP audit model |
| Supplier control | ISO 13485 4.1.5, GHTF SG3 N17, IVDR Art. 10 |
| Laboratory-side SOPs | ISO 15189:2022, CLIA where US clinical testing |

Everything in the right-hand column is a **candidate**. Confirm it applies to
this product and this market before you measure the SOP against it, and say in
the review which ones you applied.
