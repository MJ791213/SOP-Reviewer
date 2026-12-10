# Device types: making one SOP work for any device company

A generic SOP is written without knowing what the company makes. ISO 13485
is written the same way, and handles it with phrases like "as applicable" and
with clauses that apply only to some devices (sterile, implantable). A good
generic SOP does the same on purpose. A weak one does it by accident: it
either assumes one kind of product (every step is about reagent lots, or
about cleanroom gowning) or it says nothing device-specific at all and leaves
each company to discover what is missing at its first audit.

This layer of the review asks, for the SOP's subject: **what would each kind
of device company need from this procedure, and does the SOP provide it, or
at least a place for it?**

## The eight device types

| Id | Device type | The question that decides it |
|---|---|---|
| `ivd` | In vitro diagnostics: reagents, kits, calibrators, controls, IVD instruments and software | Does it examine specimens taken from the body? |
| `active` | Active / electrical and electronic devices, instruments, hardware with firmware | Does it depend on a power source? |
| `software` | SaMD, software in a device, health software, AI-enabled functions | Is it, or does it contain, software? |
| `patient-contact` | Devices with patient contact | Does any part touch the body, directly or through a fluid or gas path? |
| `sterile` | Devices supplied sterile or with a sterile barrier | Is it sold sterile? |
| `implantable` | Implantable devices | Does it stay in the body after the procedure? |
| `reusable` | Devices cleaned, disinfected or sterilized between uses | Is it processed by the user and used again? |
| `combination` | Device with a drug or biologic constituent | Does it include a medicinal product? |

A real product is usually several at once: a sterile, single-use, patient-
contacting catheter; an IVD instrument that is active, contains software and
runs reagents; an implantable, active, software-driven stimulator. The types
add up; they do not exclude each other.

`assets/device-type-modules.json` holds, for each type: when it applies, the
standards and regulations it brings, and `by_subject`, what an SOP on each
subject has to cover for it. `map_standards.py` reads it and writes, into
`applicability.json` → `device_types`, only the expectations for this SOP's
subject.

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/map_standards.py" --list-device-types
```

## Which device types to judge against

| Situation | `--device-types` | Judge against |
|---|---|---|
| Generic SOP, company unknown (the default) | `all` | Every type marked `relevant` for the subject |
| The user names what the company makes | `ivd,active,software` | Those types. Mention the others in one line under Recommendations if the SOP excludes them without saying so. |
| The user wants the standards review only | `none` | Skip the layer and say so |

## How to judge coverage

For each device type that `applicability.json` marks `relevant`:

1. Read its `expectations` for this subject.
2. Read the SOP for each one. `mentioned_in_sop` and `mentions` are keyword hits that tell you where to start, nothing more.
3. Assign one status:

| Status | Means |
|---|---|
| **Covered** | The SOP states the requirement, as a rule for all devices or as a conditional clause for this type. |
| **Covered by reference** | The SOP routes it to a named procedure ("sterilization validation is performed per [SOP-xxxx]"). Acceptable in a generic SOP; say you did not read the other procedure. |
| **Partly covered** | Some expectations are met. Say which are missing. |
| **Not covered** | The SOP is silent, and a company of this type adopting it would have a gap. |
| **Not relevant** | This subject owes this device type nothing specific (`usually not relevant` or `no specific expectation listed`). One row, no finding. |
| **Excluded** | The SOP's scope says it does not apply to this type. Not a gap, provided the scope really says so. |

Two more things to look for while reading:

- **Device-specific content stated as universal.** "Every lot shall be released by QC functional testing against the reference panel" is right for an IVD kit and meaningless for an infusion pump. In a generic SOP it should read "Where the product is an IVD reagent, …" or sit in a product-specific work instruction. Report it as a recommendation, or as an error if a company of another type could not comply with the sentence as written.
- **An "N/A" with no reason.** ISO 13485 clause 4.2.2 requires the quality manual to justify any exclusion or non-application. An SOP section that says "not applicable" should say why and for which products.

## What each subject most often owes

The data file is the full list. These are the ones a generic SOP most often
lacks:

| SOP subject | Most often missing for |
|---|---|
| Design and development | **Software**: no route to a software life cycle (IEC 62304). **Sterile**: sterilization method, packaging and shelf life not named as design inputs. **Patient contact**: no biological evaluation plan as a design output. **IVD**: "clinical evaluation" used where performance evaluation is meant. |
| Risk management | **Software**: software failure treated by probability; security risks not in the file. **IVD**: indirect harm from a wrong result not considered. **Active**: single-fault conditions and essential performance. |
| Change control | **Sterile**: no requalification assessment. **Patient contact**: no biological safety reassessment on a material or process change. **Software**: no regression scope or regulatory significance assessment. **Active**: no re-test to the safety and EMC standards. |
| Production and process control | **Sterile**: environmental and bioburden control, records per sterilization batch (ISO 13485 7.5.5). **Active**: routine electrical safety tests per unit. **Software**: build, release and deployment in place of manufacture. **IVD**: lot release testing. |
| Identification and traceability | **Implantable**: component, material and work-environment traceability, consignee records (ISO 13485 7.5.9.2). **Software**: version identification. |
| Supplier control | **Sterile**: contract sterilizer agreement. **Software**: cloud and component suppliers. **Combination**: quality agreement with the drug manufacturer. |
| Complaints, vigilance, PMS | **IVD**: indirect harm. **Implantable**: explant handling, long-term follow-up. **Software**: bug reports as complaints, vulnerability monitoring. **Combination**: both constituent parts' reporting rules. |
| Labelling and UDI | **IVD**: ISO 18113 content, RUO / IUO. **Sterile**: sterile symbol and method. **Implantable**: implant card. **Reusable**: processing instructions. **Software**: electronic labelling, UDI for standalone software. |
| Servicing and installation | **Active**: safety test after repair. **Reusable**: decontamination of returned devices. **Software**: update deployment. |
| Storage and distribution | **IVD**: cold chain. **Sterile**: barrier integrity. **Software**: electronic delivery. |

## Editions and confidence

The device-type file names standards without editions. Take the edition from
`assets/standards-register.json` / `regulatory-currency.md`, where each row
has a confidence mark and a verification date, and confirm before reporting.
Recent changes worth knowing (verified 2026-12-10 unless marked):

| Standard | Current | Note |
|---|---|---|
| ISO 10993-1 | 2025 (replaces 2018) | Regulator recognition of the 2025 edition **not confirmed**. |
| ISO 11137-1 | 2025 | Second edition. |
| ISO 17665 | 2024 | Replaces ISO 17665-1:2006 and the TS parts 2 and 3. |
| ISO 11607-1 | 2019 + Amd 1:2023 | |
| ISO 14155 | 2026 (replaces 2020) | Published March 2026. |
| ISO 15223-1 | 2021 + Amd 1:2025 | |
| ISO 11135 | 2014 | Amendment status **not confirmed**. |
| IEC 60601-1, IEC 61010-1, IEC 82304-1, IEC 81001-5-1, ISO 17664-1 | — | Editions **unverified** in the register. |
| 21 CFR Part 4 | Current | Section 4.4(b) read on the eCFR: it now refers to ISO 13485 clauses and the QMSR. |

A generic SOP should cite a standard **without its edition** in the body and
point to the company's controlled standards list for the edition. Then the
SOP does not go out of date each time a standard is revised. Recommend this
whenever a draft hard-codes editions.

## Reporting

One table, one row per device type (see `output-format.md`):

```
| Device type | Status | What a company of this type would be missing |
|---|---|---|
| Sterile | Not covered | No assessment of requalification when a change affects the product, packaging or load (§5.3 lists design, labelling and supplier impact only). |
| Software | Partly covered | §5.3 requires verification of the change; it does not require a regression scope or a regulatory significance assessment for software changes. |
| IVD | Covered | §5.3(d): "performance re-verification where the change affects reagent formulation, calibrator value assignment or cut-off". |
| Combination | Not relevant | — |
```

A **Not covered** or **Partly covered** row is an **error** when the SOP is
offered as generic (or the company makes that type), because adopting it
leaves a gap against a requirement. It is a **recommendation** when the SOP's
scope excludes the type or the user has said the company does not make it.
Give the wording to add under Proposed wording, as a conditional clause.
