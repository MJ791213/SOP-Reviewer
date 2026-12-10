# IVD-specific and laboratory standards

Bring these in by subject, and only after confirming the product is an IVD.

## Labelling and information supplied

| Standard | Position | Note |
|---|---|---|
| **ISO 15223-1:2021 (Ed. 4) + Amd 1:2025** | Symbols. | Amd 1:2025 adds a defined term for "authorized representative" and makes the `EC REP` symbol not country- or region-specific. Label specifications using that symbol should cite the base edition **and** the amendment. |
| **ISO 18113 series** | IVD information supplied by the manufacturer. Part 1 (terms, definitions, general requirements) is **2022**, 2nd edition, 6 October 2022, superseding 2009. `EN ISO 18113-1:2024` adopts the 2022 text. Parts 2 to 5 split by product type (reagents, instruments for professional use, self-testing). | Cite Part 1 **and** the part for the product type. A citation to Part 1 alone for an instrument SOP is incomplete. |
| **ISO 20417** | Information supplied by the manufacturer of medical devices, general. | **Not verified in this build.** Confirm the edition before citing. |
| **21 CFR 809.10** | US IVD labelling content. | Includes the IUO and RUO labelling statements. |
| **IVDR Annex I Chapter III** | EU information supplied with the device. | Language requirements are national. |

## Performance, traceability and stability

| Standard | Position | Use it for |
|---|---|---|
| **ISO 17511:2020** | Metrological traceability of values assigned to calibrators, trueness control materials and human samples. | Traceability SOPs, calibrator and control production, value assignment. Not the same requirement as equipment calibration (ISO 13485 7.6). |
| **ISO 15193 / 15194** | Reference measurement procedures; reference materials. | Where the SOP establishes or uses reference materials. |
| **ISO 23640:2011** | Stability evaluation of IVD reagents. Still listed as current (last reviewed 2018), **with a revision in progress at draft stage** — confirm its status before citing it as the only basis. | Stability and shelf-life SOPs, alongside CLSI EP25. |
| **ISO 20916:2019** | Clinical performance studies using specimens from human subjects — good study practice. `EN ISO 20916:2024` adopts the same text. | IVD performance study SOPs. The IVD counterpart to ISO 14155. |
| **ISO 14155:2026** | Clinical investigation of medical devices for human subjects. Fourth edition, March 2026; replaces `:2020`. | Non-IVD device studies. |
| **IVDR Annex I 9 and Annex XIII Part A** | The performance characteristics that must be addressed, and the performance evaluation plan and report. | Assay validation SOPs for the EU. |

## CLSI

CLSI dropped the old `-A` / `-An` suffixes in favour of plain numbered
editions, so an `EP05-A3`-style citation is usually **old naming**, not
necessarily the wrong document. Check the edition, not the suffix.

| Guideline | Latest edition found | Confidence |
|---|---|---|
| EP05 (precision) | 4th edition, 2025 | **Medium — sources conflict**; clsi.org still showed the 3rd edition (2014). Confirm on clsi.org. |
| EP06 (linearity) | 2nd edition, 2020 | High |
| EP07 (interference) | 3rd edition, 2018, reaffirmed as `EP07 (R2022)` | High |
| EP09 (method comparison and bias) | — | Unverified |
| EP17 (detection capability) | 2nd edition, 2012 (`EP17-A2`) — appears still current | Medium |
| EP25 (reagent stability) | 2nd edition | Medium, year unconfirmed |
| EP28 (reference intervals) | — | Unverified |

Baseline for the rows above: 2026-11-13, carried forward from the
`pillar-doc-review` skill's register and not re-verified here. Confirm before
reporting a CLSI citation as superseded.

## Laboratory-side SOPs

If the SOP belongs to an **accredited medical laboratory** rather than a device
manufacturer, the backbone changes:

| Standard | Position |
|---|---|
| **ISO 15189:2022** (4th edition, December 2022) | Medical laboratories — requirements for quality and competence. The ILAC transition deadline for accredited laboratories was December 2025, so `:2012` is firmly out of date. `EN ISO 15189:2022/A11:2023` exists for EU use. |
| **ISO/IEC 17025** | Testing and calibration laboratories; relevant for external calibration providers. |
| **CLIA (42 CFR 493)** | US clinical laboratory testing, including LDT operation. |

A laboratory SOP reviewed against ISO 13485 alone will produce findings that do
not apply and miss the ones that do. If the signals say laboratory, confirm
with the user before reviewing — pass `--laboratory` to `map_standards.py` so
the applicability table says so.

## Sterilization, packaging and environment

Rarely applicable to IVD reagents; applicable to sterile devices and to some
sample-collection products.

| Standard | Subject |
|---|---|
| ISO 11135 | Ethylene oxide sterilization |
| ISO 11137-1/-2/-3 | Radiation sterilization, dose setting, dose audit |
| ISO 17665 | Moist heat sterilization |
| ISO 14937 | General requirements for a sterilizing agent and process |
| ISO 11737-1/-2 | Bioburden; tests of sterility |
| ISO 11607-1/-2 | Sterile barrier systems; validation of packaging processes |
| ISO 14644 series | Cleanrooms and controlled environments |
| ISO 10993 series | Biological evaluation — check applicability before flagging; it rarely applies to IVD reagents |

**Editions in this family move often.** The ones verified are in
`regulatory-currency.md` (ISO 11137-1:2025, ISO 17665:2024, ISO 11607-1:2019 +
Amd 1:2023, ISO 10993-1:2025); the rest are unverified. Confirm any edition
before reporting a citation as superseded, and say in the finding that it
needs confirming against the controlled standards list.
