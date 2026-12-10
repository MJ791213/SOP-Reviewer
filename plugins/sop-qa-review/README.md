# sop-qa-review

Pre-publication QA review of a Pillar Biosciences SOP. Use it on a controlled
SOP that is about to be released.

| # | Check |
|---|---|
| 1 | The file name is the page header title, to the letter (`WI-7.4.3-01 - VERIFICATION OF PURCHASED PRODUCT`) |
| 2 | Header and footer: one id, title and revision; the header title agrees with the Qualtrax title stored in the file; page x of y; "Hardcopy is Uncontrolled"; current template (Form-0001 Rev. 10) |
| 3 | The header revision (major only) is the latest entry of the revision history table; dates in order |
| 4 | Every update the revision history lists is in the content and correct; with the previous revision, nothing changed without an entry |
| 5 | No two parts of the SOP contradict each other |
| 6 | Every standard and regulation cited is correct and current against Pillar's controlled standards list |

**Give it:** the SOP as `.docx` (or `.pdf`), and the previous revision if
there is one. **You get:** tables in the reply (document control, revision
history against content, internal consistency, regulations and standards,
errors, recommendations) and a verdict: ready to publish or not.

**Pillar's standards log** (FM-4.2.4-02) is read in its own layout. Upload the
current log with the SOP as `.xlsx` and it is used for that review. A copy can
also be built into the plugin (`check_citations.py --dump-list`, see
`tools/build_zips.py` for keeping it out of a public repository). With no log,
citations are compared with the skill's own register and reported as "confirm".

**Pillar's template facts** (template revision, footer statement, file name
pattern) are in `skills/sop-qa-review/assets/pillar-conventions.json`. Update
that file when Form-0001 is revised.

For a draft that still needs its content built up against the standards, use
`sop-compliance-content-review`.

## Install

In Claude Code:

```bash
/plugin install sop-qa-review --marketplace MJ791213/SOP-Reviewer
```

In a claude.ai account, upload `sop-qa-review-plugin.zip`.

Self-test: `python3 skills/sop-qa-review/examples/selftest.py`
