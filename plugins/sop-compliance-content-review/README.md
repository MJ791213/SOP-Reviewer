# sop-compliance-content-review

Compliance and content review of a draft or generic medical device SOP. Use
it on an SOP that is still being written, especially one meant to work for
any kind of device company.

| Layer | What is checked |
|---|---|
| Backbone | ISO 13485:2016, always |
| Subject | The standards for what the SOP is about: ISO 14971, IEC 62304, IEC 62366-1, sterilization, biocompatibility, IVD standards… (33 subjects) |
| Markets | 21 CFR 820 (QMSR) and Parts 803 / 806 / 11 / 4 for the US; IVDR and MDR for the EU |
| Device types | What the SOP owes each kind of device: IVD, active / electrical, software, patient contact, sterile, implantable, reusable, combination |
| Content | Weakened requirements, undefined qualifiers, contradictions, placeholders, citations |

**Give it:** the draft SOP as `.docx`, `.pdf` or `.md`. Optionally the markets
and the device types the company makes; without them the SOP is reviewed as a
generic procedure for any device company. **You get:** an applicability table,
a clause-by-clause gap table, a device-type coverage table, errors,
recommendations and proposed wording. Ask for a revised draft and it is
written as a new file; the original is never changed.

It does not check the file name, header, footer or revision history. Before
release, run `sop-qa-review`.

## Install

In Claude Code:

```bash
/plugin install sop-compliance-content-review --marketplace MJ791213/SOP-Reviewer
```

In a claude.ai account, upload `sop-compliance-content-review-plugin.zip`.

Self-test: `python3 skills/sop-compliance-content-review/examples/selftest.py`
