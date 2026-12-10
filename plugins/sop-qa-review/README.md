# sop-qa-review

Pre-publication QA review of a Pillar Biosciences SOP. Use it on a controlled
SOP that is about to be released.

| # | Check |
|---|---|
| 1 | The file name is the same as the page header: document id, title, revision |
| 2 | Header and footer agree in every header part; page x of y; controlled-copy statement; template id |
| 3 | The header revision is the latest entry of the revision history table |
| 4 | Every update the revision history lists is in the content and correct; with the previous revision, nothing changed without an entry |
| 5 | No two parts of the SOP contradict each other |
| 6 | Every standard and regulation cited is correct and current against Pillar's controlled standards list |

**Give it:** the SOP as `.docx` (or `.pdf`), and the previous revision if
there is one. **You get:** tables in the reply (document control, revision
history against content, internal consistency, regulations and standards,
errors, recommendations) and a verdict: ready to publish or not.

**Pillar's controlled standards list** goes in
`skills/sop-qa-review/assets/controlled-standards-list.json`, or is uploaded
with the SOP as `.xlsx` / `.csv`. Until then, citations are compared with the
skill's own register and reported as "confirm".

For a draft that still needs its content built up against the standards, use
`sop-compliance-content-review`.

## Install

In Claude Code:

```bash
/plugin install sop-qa-review --marketplace MJ791213/SOP-Reviewer
```

In a claude.ai account, upload `sop-qa-review-plugin.zip`.

Self-test: `python3 skills/sop-qa-review/examples/selftest.py`
