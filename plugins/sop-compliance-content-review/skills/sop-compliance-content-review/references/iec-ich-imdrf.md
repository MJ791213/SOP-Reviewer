# IEC, ICH, IMDRF and MDSAP

These come into a review only when the SOP's subject brings them in. None of
them replaces ISO 13485, and the ICH and IMDRF documents are not requirements
at all unless a regulator has adopted them.

## IEC — software, usability, security, electrical safety

| Standard | Current position | Use it when |
|---|---|---|
| **IEC 62304:2006/AMD1:2015** | Current published edition. Edition 2 is still in **draft** (a committee draft circulated in 2026; IEC's forecast publication is around October 2028 and sources conflict). | The device contains software, or the device **is** software. Cite as `IEC 62304:2006/AMD1:2015` or `+A1:2015`. |
| **IEC 62366-1:2015/AMD1:2020** | Current. The US consolidated adoption is `ANSI/AAMI/IEC 62366-1:2015(R2021)+AMD1:2020`. | There is a user interface. AMD1 requires **primary operating functions** to be identified and used as an input to the usability engineering process. |
| **IEC/TR 62366-2:2016** | Guidance. | As a method reference only. |
| **IEC 81001-5-1** | Health software security activities in the life cycle. | Cybersecurity SOPs; the security counterpart to 62304. |
| **IEC 82304-1** | Health software products. | Standalone software products. |
| **IEC 61010-1 and 61010-2-101** | Safety for laboratory equipment; -2-101 is the IVD particular standard. | The SOP covers IVD **instruments**, not reagents. |
| **IEC 60601-1 and its -1-x collaterals** | Electrical medical equipment. | Non-IVD electrical devices. Do not apply it to IVD instruments; 61010 is the right family. |

Do not flag `IEC 62304:2006` as outdated on its own: the amendment is the
thing to check for, and only where the amendment matters (safety
classification, legacy software). **Never cite Edition 2 as a requirement.**

Three software requirements are routinely confused, and the confusion is worth
a finding of its own:

| What the software is | Requirement |
|---|---|
| Part of the device, or is the device | IEC 62304 (plus ISO 14971) |
| Used in production or service provision | ISO 13485 **7.5.6** |
| Used in the quality management system | ISO 13485 **4.1.6** |

Each needs its own validation requirement. An SOP that applies one paragraph to
all three has a gap in two of them.

## ICH — pharmaceutical guidelines, used with care

| Guideline | Status | When it belongs in a device SOP |
|---|---|---|
| **ICH Q9(R1)** Quality risk management | Step 4, 18 January 2023 (EMA CHMP adopted 26 January 2023, effective 26 July 2023). Minor typographical corrections since; content unchanged. | Process, supplier or quality-system risk; risk-based decision making in a QMS SOP. **Not** the requirement for a device risk file — that is ISO 14971. |
| **ICH Q10** Pharmaceutical quality system | In force. | As a reference for QMS maturity language only. Citing it as a device QMS requirement is wrong. |
| **ICH E6(R3)** GCP | Principles and Annex 1 effective 23 July 2025. Annex 2 reached Step 4 in June 2026 and comes into effect **15 January 2027**. | Clinical study SOPs where the study is subject to GCP. For IVD performance studies the device-specific standard is **ISO 20916:2019**; for device clinical investigations it is **ISO 14155:2020**. |
| **ICH E8(R1)** General considerations for clinical studies | In force. | Study design sections. |

If an SOP cites `ICH E6(R2)` as current, note that the R3 package replaces it,
with Annex 2 not in effect until January 2027 — then say to confirm, because
regional implementation dates differ.

## IMDRF, GHTF and MDCG

Guidance, and nothing more, unless a regulator has adopted it. Useful ones:

| Document | Subject |
|---|---|
| IMDRF SaMD series (N10, N12, N23) | Software as a medical device: definitions, risk categorisation, QMS considerations |
| IMDRF cybersecurity N60, N70 | Medical device cybersecurity principles; legacy devices |
| IMDRF adverse event terminology (AE WG) | Coding complaints and incidents |
| IMDRF Table of Contents (ToC) documents | Submission structure |
| GHTF/SG3/N99-10:2004 | Process validation — still the reference most process validation SOPs cite |
| GHTF/SG3/N17, N18 | Supplier control; CAPA |
| MDCG documents | How EU notified bodies read the IVDR and MDR |

Two rules for citing them. First, an IMDRF or MDCG document is never the reason
an SOP is non-conforming — the finding has to rest on a standard or a
regulation, with the guidance as support. Second, these numbers move and get
superseded; confirm the number and the edition before putting it in a
recommendation.

## MDSAP

MDSAP is an **audit model**, not a requirements standard. It adds the national
requirements of the participating regulators (Australia, Brazil, Canada, Japan,
United States) and organises the audit into chapters:

| Chapter | Subject |
|---|---|
| 1 | Management |
| 2 | Device marketing authorisation and facility registration |
| 3 | Measurement, analysis and improvement (incl. CAPA) |
| 4 | Medical device adverse events and advisory notices reporting |
| 5 | Design and development |
| 6 | Production and service controls |
| 7 | Purchasing |

The audit approach document is versioned: **MDSAP AU P0002.011**, dated
3 August 2026, was the current version when this file was written, superseding
P0002.010 of 6 February 2026. **Never report a MDSAP citation as outdated
without checking the current version** — it changes more often than anything
else in this file.

Where an SOP is for an MDSAP site, the useful review question is not "does it
cite MDSAP" but "does it satisfy the national requirements the relevant chapter
brings in" — for example Canadian licence obligations in Chapter 2, or Japanese
marketing authorisation holder duties.
