# Wording an SOP so it works for any device company

Findings tell the author what is wrong. For a draft, they also need the words.
This file is how to write them: for the **Proposed wording** section of the
review, and for the revised draft when the user asks for one.

## The shape of a universal SOP

| Part | What makes it universal |
|---|---|
| **Scope** | Says which products and sites it covers in terms of the company ("all medical devices, including IVD medical devices, designed or manufactured by [Company]"), and names what is out of scope and where that is handled. |
| **Core requirement** | Stated once, for every device, in the words of the standard's intent: what must happen, who does it, what record results. |
| **Conditional requirements** | One clause per device type that needs more, each opening with its condition: "Where the device is supplied sterile, …". |
| **Scaling** | Where rigour depends on risk or class, the SOP says what it scales with ("commensurate with the risk of the product, as determined in the risk management file") and who decides. |
| **Company-specific values** | Marked placeholders, never invented numbers. |
| **Standards** | Cited without edition in the body; the edition lives in the controlled standards list. |
| **Markets** | Regulatory requirements routed through a regulatory requirements register or a table by market, not hard-coded for one country. |

## Conditional clauses

Open with the condition, state the requirement, name the record.

| Device type | Opening words |
|---|---|
| IVD | "For in vitro diagnostic medical devices, …" |
| Active / electrical | "Where the device is electrically powered, …" / "For medical electrical equipment and laboratory equipment, …" |
| Software | "Where the device is or includes software, …" |
| Patient contact | "Where the device, or any part of it, contacts the patient or user, …" |
| Sterile | "Where the device is supplied sterile, …" |
| Implantable | "For implantable devices, …" |
| Reusable | "Where the device is intended to be reprocessed and reused, …" |
| Combination | "Where the product includes a medicinal or biological constituent, …" |

Example, for a change control SOP:

> 5.3.4 Where the device is supplied sterile, the change owner shall assess
> whether the change affects the product, its packaging or the sterilization
> load configuration, and shall document whether requalification of the
> sterilization or packaging process is required. The assessment is recorded
> on [Change Request form].

Rules:

- **One condition, one clause.** Do not bury three device types in one sentence.
- **Say "where", not "if applicable".** "If applicable" tells the reader nothing about when. Name the condition.
- **Keep the core unconditional.** Only what really depends on the device type goes in a conditional clause.
- **Route long content out.** If a device type needs a page, write one sentence and point to the procedure that holds it: "Software changes additionally follow [Software Development and Maintenance Procedure]."
- **Group them** under a heading such as "Additional requirements by device type" when there are more than three, so a company can strike the ones it does not need and record why.

## Scaling by risk and class

A universal SOP cannot give one sample size, one review frequency or one
depth of supplier audit for every product. It can say what the choice depends
on, who makes it and where it is recorded:

> The extent of supplier evaluation shall be proportionate to the risk
> associated with the purchased product and its effect on the finished device
> (ISO 13485:2016 clause 7.4.1). The supplier category and the evaluation
> required for each category are defined in [Table / Attachment].

Not acceptable as scaling: "as appropriate", "as needed", "where necessary"
with nothing to say who decides or on what basis. That is discretion, and
where the standard does not allow a requirement to be waived it is an error.

## Placeholders

A generic SOP is finished by the company that adopts it. Mark every value
that is theirs to choose, the same way everywhere:

| Kind | Write |
|---|---|
| Company name, site | `[Company]`, `[Site]` |
| Document numbers | `[SOP-xxxx Title]`, `[Form: Change Request]` |
| Role titles | `[Quality Assurance Manager]`, with a note that titles are to be mapped to the company's organisation chart |
| Time limits the company sets | `[TBD – company to define: n working days]` |
| Retention periods | `[TBD – company to define: not less than the device lifetime, and not less than 2 years from release (ISO 13485:2016 4.2.5); longer where a regulation requires]` |
| Choices between options | `[Select: parametric release / release by biological indicators]` |

Where a regulation fixes the value, **it is not a placeholder**: state it,
with the source, and only for the market it belongs to. A US MDR reporting
clock is not the company's to define.

Never fill a placeholder with a plausible number. "Complaints are reviewed
within 5 working days" in a generic SOP becomes somebody's audit finding when
they adopt it unread.

## Markets

A generic SOP either:

- states requirements at the level common to its markets and routes the specifics: "Reportable events are reported to the competent authorities within the time limits listed in [Regulatory Reporting Requirements table]"; or
- carries a table by market that the company trims.

It does not cite one country's regulation as if it were the only one. Where
the draft does, propose the routed form and list the markets you assumed.

## Proposed wording in the review

For each error whose fix is new or changed text, give the words:

```
**§5.4 — verification of risk control effectiveness** (ISO 14971:2019 clause 7.2)
Add after the first sentence:
> The effectiveness of each risk control measure in reducing the risk shall
> also be verified, and the results recorded in the risk management file.
> Verification of effectiveness may be part of design validation where
> [Company] documents that it serves both purposes.
```

- Head each block with the section, the subject and the requirement it answers.
- Say where it goes: "Replace the second sentence of §5.1 with", "Add as §5.3.4".
- Write in the SOP's own voice, numbering style and terms. If the draft says "Quality" for the department, do not introduce "QA".
- Use `shall` for requirements, `should` for recommendations, `may` for permissions, and never `must`/`will` unless the draft does.
- Keep it short. A proposed paragraph longer than the section it joins means the content belongs in another procedure.
- Paraphrase the requirement; do not reproduce the text of a standard.
- Wording for a device-type gap is a conditional clause.
- If the right wording depends on a company decision, give the clause with the placeholder and say what has to be decided.

Not every finding needs wording. "Remove the duplicate definition" does not.

## The revised draft (only when the user asks)

- **A new file**, named after the original with ` - revised draft` added. Never save over the upload.
- Same format as the original when that is `.docx` or `.md`. For a PDF, write `.docx` or `.md` and say so.
- Keep the structure, the numbering and every sentence that no finding touches. This is the author's document.
- Make every change findable: in a `.docx`, highlight inserted or changed text and add a comment naming the finding; in markdown, mark with `**[REVISED]** … **[/REVISED]**` or a change table at the end. Tracked changes are better still when the tooling allows.
- Deleted text is listed in the change table with its section, not silently removed.
- Do not touch the document number, revision, approval block or revision history, beyond adding a line "Draft revision proposed by review – not approved".
- Leave placeholders as placeholders.
- In your reply, list each change with its section and the finding it answers, and list the findings you did **not** apply because they need a company decision.
- The revised draft is a proposal. It goes back through the company's own review and approval before it is anyone's procedure.
