#!/usr/bin/env python3
"""Assert the QA review pipeline still finds the defects planted in the fixtures.

    python3 examples/selftest.py [--keep]

Builds the fixture SOPs (make_fixture.py) and runs extract -> diff -> citations
on them, asserting the baseline in expected-findings.md:

  QSP-0043  every document-control defect found, in strict-template mode
  QSP-0044  a correctly controlled document: no false FAIL
  QSP-0045  Rev 2 -> Rev 3: listed updates checked against the content, changes
            nobody listed, contradictions, citations against a controlled list

It also asserts that the scripts refuse rather than guess on bad input, that
no source file is modified, and that the files shared with the other plugin
are identical copies.

It tests the mechanics, not the judgement. It cannot tell you whether a review
reads well - only whether the evidence a good review needs is still there.

Exits non-zero when any assertion fails.
"""
import argparse
import datetime
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
SCRIPTS = os.path.join(SKILL, "scripts")

PASSED = []
FAILED = []


def check(name, condition, detail=""):
    if condition:
        PASSED.append(name)
        return True
    FAILED.append("%s%s" % (name, (" - " + detail) if detail else ""))
    print("FAIL  %s%s" % (name, (" - " + detail) if detail else ""))
    return False


def run(args, expect_fail=False):
    proc = subprocess.run([sys.executable] + args, capture_output=True, text=True)
    if expect_fail:
        return proc
    if proc.returncode != 0:
        print(proc.stdout)
        print(proc.stderr, file=sys.stderr)
        sys.exit("command failed: %s" % " ".join(args))
    return proc


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def extract(path, out, *more, pillar=False):
    """Run the extractor. The QSP fixtures are on another company's template,
    so they are judged without Pillar's conventions file; the WI fixtures with it."""
    run([os.path.join(SCRIPTS, "extract_sop.py"), path, "--out", out,
         "--today", "2026-12-09"] + list(more) + ([] if pillar else ["--no-conventions"]))
    return json.load(open(os.path.join(out, "extract.json")))


def control(ex):
    return {c["id"]: c for c in ex["document_control"]["checks"]}


def fails(c):
    return sorted(k for k, v in c.items() if v["result"] == "FAIL")


def test_form_ids():
    if SCRIPTS not in sys.path:
        sys.path.insert(0, SCRIPTS)
    from docx_common import document_ids
    check("ids: FORM-0235, Form-0235 and Form 0235 are one document",
          document_ids("FORM-0235, Form-0235 and Form 0235") == ["Form-0235"],
          str(document_ids("FORM-0235, Form-0235 and Form 0235")))
    check("ids: a clause-numbered id is read whole",
          document_ids("see WI-7.4.3-01 and FM-4.2.4-02") == ["WI-7.4.3-01", "FM-4.2.4-02"])
    check("ids: a standard is not a document id", document_ids("ISO-13485 and IEC-62304") == [])


# --------------------------------------------------------------------- files
def test_skill_files():
    skill_md = open(os.path.join(SKILL, "SKILL.md")).read()
    front = skill_md.split("---")[1]
    check("SKILL.md: name is sop-qa-review", "name: sop-qa-review\n" in front)
    desc = [l for l in front.splitlines() if l.startswith("description:")]
    check("SKILL.md: has a description", bool(desc))
    if desc:
        text = desc[0][len("description:"):].strip().strip('"')
        check("SKILL.md: description fits the 1024-character upload limit",
              len(text) <= 1024, str(len(text)))
    for ref in ("document-control-checks", "revision-history-check", "internal-consistency",
                "standards-check", "regulatory-currency", "us-qmsr", "eu-ivdr-mdr",
                "ivd-and-lab-standards", "output-format"):
        check("reference %s.md exists" % ref,
              os.path.isfile(os.path.join(SKILL, "references", ref + ".md")))
        check("SKILL.md names %s.md" % ref, ref + ".md" in skill_md)
    for script in ("extract_sop.py", "doc_control.py", "consistency.py", "diff_revisions.py",
                   "check_citations.py", "docx_common.py"):
        check("script %s exists" % script, os.path.isfile(os.path.join(SCRIPTS, script)))
    for script in ("extract_sop.py", "diff_revisions.py", "check_citations.py"):
        check("SKILL.md names %s" % script, script in skill_md)
    check("no clause-by-clause scripts in this plugin",
          not os.path.exists(os.path.join(SCRIPTS, "screen_coverage.py")))

    reg = json.load(open(os.path.join(SKILL, "assets", "standards-register.json")))
    des = [e["designation"] for e in reg["entries"]]
    check("register: designations unique", len(des) == len(set(des)))
    check("register: every row has a confidence",
          all(e.get("confidence") in ("High", "Medium", "Unverified") for e in reg["entries"]))
    check("register: verified rows carry a date",
          all(e.get("verified") for e in reg["entries"] if e["confidence"] == "High"))
    ctl = json.load(open(os.path.join(SKILL, "assets", "controlled-standards-list.json")))
    check("controlled list file present with an entries array",
          isinstance(ctl.get("entries"), list))
    check("controlled list: status agrees with its content",
          (ctl["status"] == "NOT PROVIDED") == (not ctl["entries"]), ctl["status"])

    # Shared files must be the copies tools/sync_shared.py makes.
    repo = os.path.abspath(os.path.join(SKILL, "..", "..", "..", ".."))
    shared = os.path.join(repo, "shared")
    if os.path.isdir(shared):
        for root, _, names in os.walk(shared):
            for n in names:
                if n.endswith(".pyc"):
                    continue
                src = os.path.join(root, n)
                dst = os.path.join(SKILL, os.path.relpath(src, shared))
                check("shared copy in sync: %s" % os.path.relpath(src, shared),
                      os.path.isfile(dst) and sha(dst) == sha(src),
                      "run tools/sync_shared.py")


# ------------------------------------------------------------------- helpers
def test_units():
    sys.path.insert(0, SCRIPTS)
    from doc_control import parse_date, parse_file_name
    from docx_common import document_ids
    from extract_sop import running_lines

    check("dates: ISO", parse_date("2025-06-30") == (datetime.date(2025, 6, 30), False))
    check("dates: 12-Mar-2023", parse_date("12-Mar-2023") == (datetime.date(2023, 3, 12), False))
    check("dates: March 12, 2023", parse_date("March 12, 2023")[0] == datetime.date(2023, 3, 12))
    check("dates: 25/12/2024 read day-first",
          parse_date("25/12/2024") == (datetime.date(2024, 12, 25), False))
    check("dates: 03/04/2021 flagged ambiguous", parse_date("03/04/2021")[1] is True)
    check("dates: 'Pending approval' is not a date", parse_date("Pending approval")[0] is None)

    f = parse_file_name("QSP-0045 Complaint Handling Procedure Rev 3.docx")
    check("file name: id", f["ids"] == ["QSP-0045"], str(f))
    check("file name: title", f["title"] == "Complaint Handling Procedure", str(f))
    check("file name: revision", f["revision"] == "3", str(f))
    f = parse_file_name("b84b4eee-DES-0028_Assay_Design_Specification_Rev8.01.docx")
    check("file name: upload prefix stripped", f["ids"] == ["DES-0028"], str(f))
    check("file name: minor revision read", f["revision"] == "8.01", str(f))
    check("file name: underscores are spaces", f["title"] == "Assay Design Specification", str(f))
    f = parse_file_name("QSP-0045 Complaint Handling Procedure Rev 3 DRAFT (2).docx")
    check("file name: draft and copy markers listed",
          {n.lower() for n in f["noise"]} == {"draft", "(2)"}, str(f))
    check("file name: draft markers not part of the title",
          f["title"] == "Complaint Handling Procedure", str(f))
    f = parse_file_name("QSP-0045.docx")
    check("file name: no title is None, not ''", f["title"] is None, str(f))
    f = parse_file_name("Complaint Handling Procedure.docx")
    check("file name: no id found when there is none", f["ids"] == [], str(f))

    ids = document_ids("See QSP-0004, FRM-0210 and ISO 13485:2016, IEC 62304, CLSI EP25, "
                       "21 CFR 820.")
    check("document ids: standards are not document ids",
          ids == ["QSP-0004", "FRM-0210"], str(ids))

    pages = ["QSP-0042 Rev. 3\nbody one\nPage 1 of 3",
             "QSP-0042 Rev. 3\nbody two\nPage 2 of 3",
             "QSP-0042 Rev. 3\nbody three\nPage 3 of 3"]
    head, foot = running_lines(pages)
    check("pdf: repeated header line found", any("QSP-0042" in h for h in head), str(head))
    check("pdf: page-number footer family found", any("Page" in x for x in foot), str(foot))
    check("pdf: body text is not treated as running",
          not any("body" in h for h in head + foot))


# ------------------------------------------------------- QSP-0043: every defect
def test_defects(work):
    path = os.path.join(work, "QSP-0043_Training_Rev4.docx")
    before = sha(path)
    c = control(extract(path, os.path.join(work, "c43"), "--strict-template"))
    expect = {
        "FN-1": "PASS", "FN-2": "FAIL", "FN-3": "PASS",
        "HDR-1": "PASS", "HDR-2": "FAIL", "HDR-3": "FAIL", "HDR-3b": "FAIL",
        "HDR-4": "PASS", "HDR-5": "FAIL", "HDR-6": "FAIL", "HDR-7": "PASS",
        "FTR-1": "PASS", "FTR-2": "FAIL", "FTR-3": "FAIL", "FTR-4": "FAIL",
        "REV-1": "PASS", "REV-2": "PASS", "REV-3": "FAIL", "REV-4": "PASS",
        "REV-5": "FAIL", "REV-6": "PASS", "REV-7": "REVIEW", "REV-8": "FAIL",
        "REV-9": "FAIL", "REV-10": "FAIL",
    }
    for cid, result in expect.items():
        got = c.get(cid, {}).get("result")
        check("QSP-0043: %s is %s" % (cid, result), got == result, "%s: %s" % (got, c.get(cid)))
    check("QSP-0043: no check outside the baseline", set(c) == set(expect),
          str(sorted(set(c) ^ set(expect))))
    check("QSP-0043: shortened file name title quoted against the header title",
          "file name title: Training" in c["FN-2"]["evidence"]
          and "shortened" in c["FN-2"]["note"], str(c["FN-2"]))
    check("QSP-0043: both header ids quoted",
          "QSP-0034" in str(c["HDR-2"]) and "QSP-0043" in str(c["HDR-2"]))
    check("QSP-0043: first-page header title named",
          "Equipment Calibration" in str(c["HDR-3"]["evidence"]))
    check("QSP-0043: header Rev 4 vs latest Rev 3",
          c["HDR-5"].get("header_revision") == "4" and c["HDR-5"].get("history_latest") == "3",
          str(c["HDR-5"]))
    check("QSP-0043: typed page number quoted", "Page 1 of 3" in c["HDR-6"]["note"])
    check("QSP-0043: footer revision conflict named", "footer ['3']" in c["FTR-4"]["note"],
          c["FTR-4"].get("note"))
    note5 = c["REV-5"]["note"]
    check("QSP-0043: date before an earlier revision", "before Rev 1" in note5, note5)
    check("QSP-0043: future date against --today", "after today (2026-12-09)" in note5, note5)
    check("QSP-0043: ambiguous date flagged", "03/04/2021" in note5, note5)
    check("QSP-0043: vague description quoted", "Updated." in str(c["REV-7"]), str(c["REV-7"]))
    check("QSP-0043: missing section 7.3 named", "7.3" in str(c["REV-9"]["evidence"]))

    # Without the strict template the footer checks ask, they do not fail.
    c2 = control(extract(path, os.path.join(work, "c43-lenient")))
    check("QSP-0043: without --strict-template, FTR-2 is REVIEW",
          c2["FTR-2"]["result"] == "REVIEW", str(c2["FTR-2"]))
    check("QSP-0043: without --strict-template, FTR-3 is REVIEW",
          c2["FTR-3"]["result"] == "REVIEW", str(c2["FTR-3"]))

    # The real name of a renamed upload.
    c3 = control(extract(path, os.path.join(work, "c43-name"), "--strict-template", "--name",
                         "QSP-0043 Training Procedure Rev 3 draft.docx"))
    check("--name: the given file name is the one checked",
          "QSP-0043 Training Procedure Rev 3 draft.docx" in str(c3["FN-1"]["evidence"]))
    check("--name: matching title passes", c3["FN-2"]["result"] == "PASS", str(c3["FN-2"]))
    check("--name: file name Rev 3 against header Rev 4 fails",
          c3["FN-3"]["result"] == "FAIL", str(c3["FN-3"]))
    check("--name: draft marker fails", c3.get("FN-4", {}).get("result") == "FAIL",
          str(c3.get("FN-4")))
    c4 = control(extract(path, os.path.join(work, "c43-noid"), "--name", "Training.docx"))
    check("--name: a file name without a document id fails FN-1",
          c4["FN-1"]["result"] == "FAIL", str(c4["FN-1"]))
    c5 = control(extract(path, os.path.join(work, "c43-otherid"), "--name",
                         "QSP-0099 Training Procedure.docx"))
    check("--name: a different document id fails FN-1", c5["FN-1"]["result"] == "FAIL",
          str(c5["FN-1"]))
    check("--name: no revision in the file name is N/A", c5["FN-3"]["result"] == "N/A",
          str(c5["FN-3"]))
    check("QSP-0043: source file not modified", sha(path) == before)


# ------------------------------------------ QSP-0044: correct, awkwardly written
def test_clean(work):
    path = os.path.join(work, "QSP-0044 Internal Audit Procedure Rev 2.docx")
    ex = extract(path, os.path.join(work, "c44"), "--strict-template")
    c = control(ex)
    check("QSP-0044: no false FAIL in strict-template mode", not fails(c),
          str({k: c[k] for k in fails(c)}))
    for cid in ("FN-1", "FN-2", "FN-3"):
        check("QSP-0044: %s passes" % cid, c[cid]["result"] == "PASS", str(c[cid]))
    check("QSP-0044: no FN-4 row when the file name is clean", "FN-4" not in c)
    check("QSP-0044: bare header revision corroborated",
          c["HDR-4"]["result"] == "PASS"
          and c["HDR-4"].get("confidence") == "inferred-corroborated", str(c["HDR-4"]))
    check("QSP-0044: page-field cell '1' not read as the revision",
          ex["document"]["revision"] == "2", str(ex["document"]))
    check("QSP-0044: template id not read as a second document id",
          c["HDR-2"]["result"] == "PASS", str(c["HDR-2"]))
    check("QSP-0044: PAGE/NUMPAGES fields recognised", c["HDR-6"]["result"] == "PASS")
    check("QSP-0044: controlled-copy statement found", c["FTR-2"]["result"] == "PASS")
    check("QSP-0044: template id found",
          c["FTR-3"]["result"] == "PASS" and "FRM-0001" in str(c["FTR-3"]["evidence"]))
    check("QSP-0044: 'Change Order' column recognised", c["REV-8"]["result"] == "PASS")
    check("QSP-0044: no consistency candidates on a clean document",
          not any(ex["consistency"]["summary"].values()), str(ex["consistency"]["summary"]))


# -------------------------------------------- QSP-0045: one revision to the next
def test_revision(work):
    old_path = os.path.join(work, "QSP-0045 Complaint Handling Procedure Rev 2.docx")
    new_path = os.path.join(work, "QSP-0045 Complaint Handling Procedure Rev 3.docx")
    before = sha(old_path), sha(new_path)
    old_dir, new_dir = os.path.join(work, "r2"), os.path.join(work, "r3")
    old = extract(old_path, old_dir, "--strict-template")
    new = extract(new_path, new_dir, "--strict-template")

    check("QSP-0045 Rev 2: no document-control FAIL", not fails(control(old)),
          str(fails(control(old))))
    c = control(new)
    check("QSP-0045 Rev 3: the only document-control FAIL is REV-9", fails(c) == ["REV-9"],
          str(fails(c)))
    check("QSP-0045 Rev 3: REV-9 names section 5.6", "5.6" in str(c["REV-9"]["evidence"]))
    check("QSP-0045 Rev 3: file name agrees with the header",
          all(c[k]["result"] == "PASS" for k in ("FN-1", "FN-2", "FN-3")))
    claims = new["document_control"]["latest_entry_claims"]
    check("Rev 3: the latest entry is split into two claims", len(claims) == 2, str(claims))
    check("Rev 3: claim 1 cites 5.1, which exists",
          claims[0]["sections_cited"] == ["5.1"] and claims[0]["sections_exist"] is True)
    check("Rev 3: claim 2 cites 5.6, which does not exist",
          claims[1]["sections_cited"] == ["5.6"] and claims[1]["sections_exist"] is False)

    # ------------------------------------------------ internal consistency
    con = new["consistency"]
    q = con["quantity_conflicts"]
    check("consistency: one quantity conflict", len(q) == 1, str(q))
    if q:
        values = {q[0]["a"]["value"], q[0]["b"]["value"]}
        check("consistency: 7 years against 10 years", values == {"7 years", "10 years"},
              str(values))
        check("consistency: both sides carry their section and sentence",
              all(q[0][s]["section"] and q[0][s]["sentence"] for s in ("a", "b")))
    a = con["approval_conflicts"]
    check("consistency: one approval conflict", len(a) == 1, str(a))
    if a:
        roles = set(a[0]["a"]["roles"]) | set(a[0]["b"]["roles"])
        check("consistency: QA Manager against RA Director",
              roles == {"Quality Assurance Manager", "Regulatory Affairs Director"}, str(roles))
    check("consistency: ISO 13485 cited with two editions",
          [e["standard"] for e in con["edition_conflicts"]] == ["ISO 13485"]
          and {x["edition"] for x in con["edition_conflicts"][0]["editions"]} == {"2003", "2016"},
          str(con["edition_conflicts"]))
    check("consistency: reference to a missing Section 5.7",
          [m["reference"] for m in con["missing_sections"]] == ["Section 5.7"],
          str(con["missing_sections"]))
    check("consistency: FRM-0210 used and not listed in References",
          [m["document"] for m in con["cited_not_listed"]] == ["FRM-0210"],
          str(con["cited_not_listed"]))
    check("consistency: 'Adverse event' defined and not used",
          [m["term"] for m in con["defined_not_used"]] == ["Adverse event"],
          str(con["defined_not_used"]))
    check("consistency: Regulatory Affairs Director acts without a responsibility",
          [m["role"] for m in con["roles_not_assigned"]] == ["Regulatory Affairs Director"],
          str(con["roles_not_assigned"]))
    check("consistency: every quantity statement listed for the reviewer",
          {x["value"] for x in con["quantities"]} >=
          {"1 working day", "45 calendar days", "7 years", "10 years"},
          str([x["value"] for x in con["quantities"]]))
    check("consistency: the scan calls its output candidates", "candidate" in con["note"].lower())
    old_con = old["consistency"]["summary"]
    check("consistency: Rev 2 has no conflict candidates",
          not any(old_con[k] for k in ("quantity_conflicts", "approval_conflicts",
                                       "edition_conflicts", "missing_sections")), str(old_con))

    # ------------------------------------------------------------- the diff
    run([os.path.join(SCRIPTS, "diff_revisions.py"), "--old",
         os.path.join(old_dir, "extract.json"), "--new",
         os.path.join(new_dir, "extract.json"), "--out", new_dir])
    d = json.load(open(os.path.join(new_dir, "diff.json")))
    check("diff: revisions read as 2 and 3",
          d["old"]["revision"] == "2" and d["new"]["revision"] == "3")
    check("diff: substantive differences found", d["summary"]["substantive"] >= 5,
          str(d["summary"]))
    by_claim = {x["claim"]: x for x in d["claims"]}
    logged = by_claim.get("Section 5.1: complaints logged within 1 working day")
    check("diff: the listed 5.1 update is supported by a difference",
          bool(logged and logged["supported_by"]), str(logged))
    supported = [d["changes"][s["change"]] for s in (logged or {}).get("supported_by", [])]
    check("diff: that difference is 2 working days -> 1 working day",
          any("2 working days" in (x.get("old") or "") and "1 working day" in (x.get("new") or "")
              for x in supported), str(supported))
    check("diff: 'Added section 5.6 Trending' is claimed but not done",
          [x["claim"] for x in d["claimed_not_done"]] == ["Added section 5.6 Trending"],
          str(d["claimed_not_done"]))
    unlisted = " | ".join((x.get("new") or "") for x in d["done_not_claimed"])
    check("diff: 30 -> 45 calendar days is not listed in the revision history",
          "45 calendar days" in unlisted, unlisted)
    check("diff: the changed approver is not listed",
          "Regulatory Affairs Director shall approve" in unlisted, unlisted)
    check("diff: the 7-year retention sentence is not listed", "7 years" in unlisted, unlisted)
    period = [x for x in d["done_not_claimed"] if "45 calendar days" in (x.get("new") or "")]
    check("diff: the numbers that moved are given",
          bool(period) and any(n.get("old") and "30" in n["old"] and "45" in (n.get("new") or "")
                               for n in period[0]["numeric_deltas"]),
          str(period and period[0]["numeric_deltas"]))
    check("diff: the listed 5.1 change is not reported as unlisted",
          "1 working day" not in unlisted, unlisted)
    check("diff: not claimed as administrative only", d["administrative_only_claimed"] is False)
    check("diff: says its matching is a suggestion", "suggest" in d["note"].lower()
          or "reviewer" in d["note"].lower(), d["note"])

    proc = run([os.path.join(SCRIPTS, "diff_revisions.py"), "--old",
                os.path.join(new_dir, "extract.json"), "--new",
                os.path.join(old_dir, "extract.json"), "--out", os.path.join(work, "swapped")],
               expect_fail=True)
    check("diff: swapped revisions are refused", proc.returncode != 0)
    check("diff: the refusal says the files look swapped", "swapped" in proc.stderr, proc.stderr)

    # The same revision against itself: nothing changed, every claim unsupported.
    run([os.path.join(SCRIPTS, "diff_revisions.py"), "--old",
         os.path.join(new_dir, "extract.json"), "--new",
         os.path.join(new_dir, "extract.json"), "--out", os.path.join(work, "same"), "--force"])
    same = json.load(open(os.path.join(work, "same", "diff.json")))
    check("diff: a revision against itself has no differences",
          same["summary"]["changes"] == 0, str(same["summary"]))
    check("diff: then every claim is claimed but not done",
          len(same["claimed_not_done"]) == 2, str(same["claimed_not_done"]))

    # ------------------------------------------------------------ citations
    listed = os.path.join(work, "controlled-standards-list.csv")
    run([os.path.join(SCRIPTS, "check_citations.py"), "--extract",
         os.path.join(new_dir, "extract.json"), "--out", new_dir, "--controlled-list", listed])
    ci = json.load(open(os.path.join(new_dir, "citations.json")))
    check("citations: the controlled list was used",
          ci["controlled_list"]["used"] and ci["controlled_list"]["entries"] == 4,
          str(ci["controlled_list"]))
    rows = {(r["designation"], r["edition_cited"]): r for r in ci["citations"]}
    r03 = rows.get(("ISO 13485", "2003"))
    check("citations: ISO 13485:2003 differs from the controlled list",
          bool(r03) and r03["result"] == "EDITION DIFFERS" and r03["list_edition"] == "2016"
          and r03["basis"] == "controlled list", str(r03))
    r16 = rows.get(("ISO 13485", "2016"))
    check("citations: ISO 13485:2016 matches the controlled list",
          bool(r16) and r16["result"] == "OK" and r16["basis"] == "controlled list", str(r16))
    cfr = [r for r in ci["citations"] if "CFR" in r["designation"]]
    check("citations: a regulation is not 'not on list' against a standards-only list",
          bool(cfr) and all(r["result"] != "NOT ON LIST" for r in cfr), str(cfr))
    check("citations: a regulation answered by the register says so",
          all("register" in r["basis"] for r in cfr), str([r["basis"] for r in cfr]))
    check("citations: two editions of ISO 13485 reported",
          [x["designation"] for x in ci["edition_conflicts"]] == ["ISO 13485"])
    check("citations: 'Quality System Regulation' reported as retired wording",
          any("Quality System Regulation" in w["term"] for w in ci["retired_wording"]),
          str(ci["retired_wording"]))

    # No list: the register answers, and every result says "confirm".
    reg_dir = os.path.join(work, "register-only")
    proc = run([os.path.join(SCRIPTS, "check_citations.py"), "--extract",
                os.path.join(new_dir, "extract.json"), "--out", reg_dir,
                "--no-controlled-list"])
    check("citations: without a list the output says 'skill register only'",
          "skill register only" in proc.stdout, proc.stdout)
    ci2 = json.load(open(os.path.join(reg_dir, "citations.json")))
    check("citations: without a list, no result claims the controlled list",
          not ci2["controlled_list"]["used"]
          and all(r["basis"] != "controlled list" for r in ci2["citations"]))
    check("citations: register-based results ask to confirm",
          all("confirm" in r["basis"] for r in ci2["citations"] if r["basis"] != "none"))

    # A list that marks the cited edition withdrawn, and one that omits the standard.
    j = os.path.join(work, "list.json")
    json.dump({"name": "test list", "entries": [
        {"designation": "ISO 14971", "edition": "2019", "status": "active"},
        {"designation": "21 CFR 820", "status": "active"}]}, open(j, "w"))
    run([os.path.join(SCRIPTS, "check_citations.py"), "--extract",
         os.path.join(new_dir, "extract.json"), "--out", os.path.join(work, "json-list"),
         "--controlled-list", j])
    ci3 = json.load(open(os.path.join(work, "json-list", "citations.json")))
    iso = [r for r in ci3["citations"] if r["designation"] == "ISO 13485"]
    check("citations: a standard missing from the list is NOT ON LIST",
          bool(iso) and all(r["result"] == "NOT ON LIST" for r in iso), str(iso))

    empty = os.path.join(work, "empty.csv")
    open(empty, "w").write("Standard,Edition\n")
    proc = run([os.path.join(SCRIPTS, "check_citations.py"), "--extract",
                os.path.join(new_dir, "extract.json"), "--out", work,
                "--controlled-list", empty], expect_fail=True)
    check("citations: an unreadable controlled list is refused, not ignored",
          proc.returncode != 0, proc.stdout)

    check("QSP-0045: source files not modified", (sha(old_path), sha(new_path)) == before)


# ------------------------------------------------- Pillar's template (WI-...)
def test_pillar(work):
    conv = json.load(open(os.path.join(SKILL, "assets", "pillar-conventions.json")))
    tpl = conv["footer"]["template"]
    check("conventions: template id and revision recorded",
          tpl["id"] == "Form-0001" and str(tpl["revision"]) == "10", str(tpl))
    check("conventions: header shows the major revision only",
          conv["header"]["revision"] == "major only")
    check("conventions: the file name carries no revision",
          conv["file_name"]["carries_revision"] is False)

    path = os.path.join(work, "WI-7.5.1-03 - REAGENT LABELLING.docx")
    before = sha(path)
    ex = extract(path, os.path.join(work, "p03"), pillar=True)
    c = control(ex)
    check("WI-7.5.1-03: document id read from the eQMS title field",
          ex["document"].get("doc_id") == "WI-7.5.1-03", str(ex["document"]))
    check("WI-7.5.1-03: title read without the id", ex["document"]["header_title"] == "REAGENT LABELLING",
          str(ex["document"]))
    check("WI-7.5.1-03: revision 4, not the template's Rev. 10",
          ex["document"]["revision"] == "4", str(ex["document"]))
    check("WI-7.5.1-03: eQMS properties read",
          ex["custom_properties"].get("##NUMBER##") == "WI-7.5.1-03"
          and ex["custom_properties"].get("##REVISION##") == "3", str(ex["custom_properties"]))
    check("WI-7.5.1-03: header title recorded as a property field",
          "##TITLE##" in (ex["headers"][0].get("property_fields") or []), str(ex["headers"]))
    bad = sorted(k for k, v in c.items() if v["result"] in ("FAIL", "REVIEW"))
    check("WI-7.5.1-03: nothing fails and nothing is left to review", not bad,
          str({k: c[k] for k in bad}))
    check("WI-7.5.1-03: HDR-3 passes against the eQMS title property",
          c["HDR-3"]["result"] == "PASS" and "eQMS title property" in c["HDR-3"]["note"],
          str(c["HDR-3"]))
    check("WI-7.5.1-03: no effective date is N/A, not a question",
          c["HDR-7"]["result"] == "N/A" and "Qualtrax" in c["HDR-7"]["note"], str(c["HDR-7"]))
    check("WI-7.5.1-03: properties of Rev 3 under a Rev 4 header pass",
          c["HDR-8"]["result"] == "PASS" and "next revision" in c["HDR-8"]["note"],
          str(c["HDR-8"]))
    check("WI-7.5.1-03: file name is the header title to the letter",
          c["FN-2"]["result"] == "PASS" and "character for character" in c["FN-2"]["note"],
          str(c["FN-2"]))
    check("WI-7.5.1-03: footer statement inside a content control is read",
          c["FTR-2"]["result"] == "PASS", str(c["FTR-2"]))
    check("WI-7.5.1-03: Form-0001 Rev. 10 is the current template",
          c["FTR-3"]["result"] == "PASS" and c["FTR-3"].get("template_revision") == "10"
          and "current template" in c["FTR-3"]["note"], str(c["FTR-3"]))
    check("WI-7.5.1-03: template revision not read as a footer revision",
          c["FTR-4"]["result"] == "N/A", str(c["FTR-4"]))
    dates = {e["rev"]: e["date"] for e in ex["document_control"]["revision_history"]["entries"]}
    check("WI-7.5.1-03: dates without separators are read",
          dates == {"1": "2023-05-02", "2": "2024-03-03", "3": "2024-08-16", "4": "2025-02-11"},
          str(dates))
    check("WI-7.5.1-03: mixed date formats are a recommendation, not a failure",
          c["REV-5"]["result"] == "PASS" and "written 3 ways" in c["REV-5"]["note"],
          str(c["REV-5"]))
    check("WI-7.5.1-03: history date agrees with the eQMS publication date",
          c["REV-11"]["result"] == "PASS", str(c["REV-11"]))
    check("WI-7.5.1-03: no change-order column is N/A", c["REV-8"]["result"] == "N/A")

    c2 = control(extract(path, os.path.join(work, "p03-case"), "--name",
                         "WI-7.5.1-03 - Reagent Labelling.docx", pillar=True))
    check("WI-7.5.1-03: a file name in other capitals is not the same string",
          c2["FN-2"]["result"] == "REVIEW" and "REAGENT LABELLING" in c2["FN-2"]["note"],
          str(c2["FN-2"]))
    c3 = control(extract(path, os.path.join(work, "p03-rev"), "--name",
                         "WI-7.5.1-03 - REAGENT LABELLING Rev 4.docx", pillar=True))
    check("WI-7.5.1-03: a revision in the file name is against the convention",
          c3["FN-3"]["result"] == "REVIEW" and "no revision" in c3["FN-3"]["note"],
          str(c3["FN-3"]))
    c4 = control(extract(path, os.path.join(work, "p03-rev3"), "--name",
                         "WI-7.5.1-03 - REAGENT LABELLING Rev 3.docx", pillar=True))
    check("WI-7.5.1-03: a wrong revision in the file name fails",
          c4["FN-3"]["result"] == "FAIL", str(c4["FN-3"]))
    c5 = control(extract(path, os.path.join(work, "p03-generic")))
    check("--no-conventions: no effective date is a question again",
          c5["HDR-7"]["result"] == "REVIEW", str(c5["HDR-7"]))
    check("--no-conventions: the template revision is left to the reviewer",
          c5["FTR-3"]["result"] == "PASS" and "Confirm" in c5["FTR-3"]["note"], str(c5["FTR-3"]))
    check("WI-7.5.1-03: source file not modified", sha(path) == before)

    path = os.path.join(work, "WI-7.5.1-04 - EQUIPMENT CLEANING AND MAINTENANCE.docx")
    c = control(extract(path, os.path.join(work, "p04"), pillar=True))
    expect = {"HDR-3": "FAIL", "FN-2": "FAIL", "FTR-3": "FAIL", "REV-9": "FAIL",
              "HDR-8": "REVIEW", "FTR-2": "REVIEW", "REV-5": "REVIEW", "REV-11": "REVIEW"}
    for cid, result in expect.items():
        check("WI-7.5.1-04: %s is %s" % (cid, result), c[cid]["result"] == result, str(c[cid]))
    other = sorted(k for k, v in c.items()
                   if v["result"] in ("FAIL", "REVIEW") and k not in expect)
    check("WI-7.5.1-04: nothing else fails or asks", not other, str({k: c[k] for k in other}))
    check("WI-7.5.1-04: stale header title field named",
          "stale" in c["HDR-3"]["note"]
          and "EQUIPMENT CLEANING AND MAINTENANCE" in str(c["HDR-3"]["evidence"]),
          str(c["HDR-3"]))
    check("WI-7.5.1-04: footer template Rev. 9 against Rev. 10",
          "Rev. 9" in c["FTR-3"]["note"] and "Rev. 10" in c["FTR-3"]["note"], str(c["FTR-3"]))
    check("WI-7.5.1-04: retyped footer statement quoted against the template's",
          "Hardcopy is Uncontrolled" in c["FTR-2"]["note"], str(c["FTR-2"]))
    check("WI-7.5.1-04: properties of Rev 3 under a Rev 6 header ask about the starting copy",
          "Rev 5" in c["HDR-8"]["note"], str(c["HDR-8"]))
    check("WI-7.5.1-04: an earlier entry's date out of order is REVIEW, and says which",
          "Rev 3 is dated 2022-01-06, before Rev 2" in c["REV-5"]["note"], str(c["REV-5"]))
    check("WI-7.5.1-04: history date a year before the eQMS publication date",
          "365 days" in c["REV-11"]["note"], str(c["REV-11"]))
    ev = " | ".join(c["REV-9"]["evidence"])
    check("WI-7.5.1-04: section 5.4 cited for a title that is section 5.3",
          "cites section 5.4" in ev and "is section 5.3 here" in ev, ev)
    check("WI-7.5.1-04: step 5.2.4 left to the reviewer, not failed",
          "confirm step 5.2.4" in ev, ev)
    check("WI-7.5.1-04: removal from a missing section left to the reviewer",
          "former section 5.6" in ev, ev)
    check("WI-7.5.1-04: one broken citation, two to check by eye",
          c["REV-9"]["latest_entry_broken"] == 1 and c["REV-9"]["latest_entry_by_eye"] == 2,
          str(c["REV-9"]))


# ------------------------------------------- a standards log in Pillar's layout
def test_standards_log(work):
    log = os.path.join(work, "standards-log.xlsx")
    out = os.path.join(work, "log")
    proc = run([os.path.join(SCRIPTS, "check_citations.py"), "--dump-list", log, "--out", out,
                "--source-document", "FM-4.2.4-02 - STANDARDS LOG", "--source-revision", "9"])
    d = json.load(open(os.path.join(out, "controlled-standards-list.json")))
    e = {x["line"]: x for x in d["entries"]}
    check("log: every data row read, the cover sheet ignored", len(d["entries"]) == 10,
          proc.stdout)
    check("log: body and number joined", e["1"]["designation"] == "ISO 13485"
          and e["10"]["designation"] == "IEC 62304", str(e["1"]))
    check("log: adoption prefixes dropped", e["4"]["designation"] == "ISO 15223-1", str(e["4"]))
    check("log: amendment year is not an edition",
          e["2"]["editions"] == ["2019"] and e["2"]["amendments"] == ["A11:2021"], str(e["2"]))
    check("log: ISO and EN editions both kept",
          e["4"]["editions"] == ["2021"] and e["4"]["amendments"] == ["A1:2025"], str(e["4"]))
    check("log: CLSI edition ordinal read", e["5"]["designation"] == "CLSI EP05"
          and e["5"]["edition_ordinal"] == 4 and e["5"]["editions"] == ["2025"], str(e["5"]))
    check("log: a regulation carries no edition",
          e["6"]["designation"] == "21 CFR 820" and e["6"]["editions"] == [], str(e["6"]))
    check("log: guidance without a number kept by title",
          e["7"]["designation"] is None and e["7"]["kind"] == "guidance", str(e["7"]))
    check("log: IVDR recognised", e["8"]["designation"] == "IVDR", str(e["8"]))
    check("log: legacy rows marked, misspelt or not",
          e["3"]["status"] == "legacy" and e["9"]["status"] == "legacy"
          and e["2"]["status"] == "active", str([e["3"]["status"], e["9"]["status"]]))
    check("log: source document recorded",
          d["source_document"] == "FM-4.2.4-02 - STANDARDS LOG" and d["status"] == "PROVIDED")

    md = os.path.join(work, "WI-8.2.6-09 - STABILITY TESTING.md")
    open(md, "w").write(
        "# STABILITY TESTING\n\n## 1 PURPOSE\n\nThis work instruction describes stability "
        "testing.\n\n## 2 REFERENCES\n\n- ISO 14971:2007\n- EN ISO 14971:2019\n"
        "- CLSI EP05-A3\n- ISO 15223-1:2021\n- 21 CFR 820\n- 21 CFR 803\n- ISO/TR 14969\n"
        "- IEC 62366-1:2015\n- IEC 62304:2006\n"
        "- FDA guidance Applying Human Factors and Usability Engineering to Medical Devices\n\n"
        "## 3 PROCEDURE\n\nPrecision shall be evaluated per CLSI EP05-A3.\n")
    ex_dir = os.path.join(work, "log-sop")
    extract(md, ex_dir)
    for src in (log, os.path.join(out, "controlled-standards-list.json")):
        run([os.path.join(SCRIPTS, "check_citations.py"), "--extract",
             os.path.join(ex_dir, "extract.json"), "--out", ex_dir, "--controlled-list", src])
        ci = json.load(open(os.path.join(ex_dir, "citations.json")))
        tag = "log (%s)" % os.path.splitext(src)[1]
        rows = {(r["designation"], r["edition_cited"]): r for r in ci["citations"]}
        r = rows.get(("ISO 14971", "2007"))
        check("%s: a superseded edition differs, the legacy row is not the answer" % tag,
              bool(r) and r["result"] == "EDITION DIFFERS" and r["list_edition"] == "2019",
              str(r))
        r = rows.get(("ISO 14971", "2019"))
        check("%s: EN ISO 14971:2019 matches" % tag, bool(r) and r["result"] == "OK", str(r))
        r = rows.get(("CLSI EP05", None))
        check("%s: EP05-A3 against a 4th edition differs" % tag,
              bool(r) and r["result"] == "EDITION DIFFERS" and "4th ed" in r["detail"], str(r))
        r = rows.get(("ISO 15223-1", "2021"))
        check("%s: ISO 15223-1:2021 matches" % tag, bool(r) and r["result"] == "OK", str(r))
        r = rows.get(("21 CFR 820", None))
        check("%s: a listed regulation is OK without an edition" % tag,
              bool(r) and r["result"] == "OK", str(r))
        r = rows.get(("21 CFR 803", None))
        check("%s: a regulation missing from a list that carries regulations" % tag,
              bool(r) and r["result"] == "NOT ON LIST", str(r))
        r = rows.get(("ISO/TR 14969", None))
        check("%s: a legacy row is reported as such" % tag,
              bool(r) and r["result"] == "EDITION DIFFERS" and "legacy" in r["detail"], str(r))
        r = rows.get(("IEC 62366-1", "2015"))
        check("%s: a standard the log does not carry" % tag,
              bool(r) and r["result"] == "NOT ON LIST", str(r))
        r = rows.get(("IEC 62304", "2006"))
        check("%s: IEC 62304:2006 matches 2006+A1:2015" % tag,
              bool(r) and r["result"] == "OK", str(r))
        g = ci["guidance_cited_by_title"]
        check("%s: guidance found by its title" % tag,
              len(g) == 1 and g[0]["title"].startswith("Applying Human Factors")
              and g[0]["result"] == "OK", str(g))


# --------------------------------------------------------------- other input
def test_other_input(work):
    md = os.path.join(work, "SOP-0099 MDR Reporting.md")
    open(md, "w").write(
        "## 1.0 Purpose\n\nThis procedure defines how events are assessed under "
        "21 CFR Part 803.\n\n"
        "## 2.0 Procedure\n\n2.1 Reports are submitted within 30 calendar days.\n\n"
        "## 3.0 Revision History\n\n"
        "| Rev | Date | Description |\n|---|---|---|\n| Draft | Pending approval | New |\n")
    mx = extract(md, os.path.join(work, "md"), "--strict-template")
    c = control(mx)
    hf = [k for k in c if k.startswith(("HDR", "FTR"))]
    check("markdown: every header/footer check is REVIEW, never PASS or FAIL",
          bool(hf) and all(c[k]["result"] == "REVIEW" for k in hf),
          str({k: c[k]["result"] for k in hf}))
    check("markdown: warns that there is no page header",
          any("no page header" in w for w in mx["warnings"]), str(mx["warnings"]))
    check("markdown: revision history still checked from the body",
          c["REV-1"]["result"] == "PASS")
    check("markdown: 'Draft' is not a revision", c["REV-3"]["result"] == "FAIL")
    check("markdown: 'Pending approval' is not a date", c["REV-5"]["result"] == "FAIL")
    check("markdown: a draft latest entry cannot be published", c["REV-6"]["result"] == "FAIL")
    check("markdown: file name id read", c["FN-1"]["result"] in ("PASS", "REVIEW"),
          str(c["FN-1"]))

    proc = run([os.path.join(SCRIPTS, "extract_sop.py"), os.path.join(work, "nope.docx"),
                "--out", work], expect_fail=True)
    check("extract: a missing file is refused", proc.returncode != 0)
    rtf = os.path.join(work, "notes.rtf")
    open(rtf, "w").write("not a document")
    proc = run([os.path.join(SCRIPTS, "extract_sop.py"), rtf, "--out", work], expect_fail=True)
    check("extract: an unsupported file type is refused", proc.returncode != 0)
    check("extract: the refusal names the supported types", ".docx" in proc.stderr, proc.stderr)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep", action="store_true", help="keep the generated files")
    args = ap.parse_args()

    work = tempfile.mkdtemp(prefix="sop-qa-selftest-")
    try:
        test_skill_files()
        test_form_ids()
        test_units()
        run([os.path.join(HERE, "make_fixture.py"), "--out", work])
        for name in ("QSP-0043_Training_Rev4.docx",
                     "QSP-0044 Internal Audit Procedure Rev 2.docx",
                     "QSP-0045 Complaint Handling Procedure Rev 2.docx",
                     "QSP-0045 Complaint Handling Procedure Rev 3.docx",
                     "WI-7.5.1-03 - REAGENT LABELLING.docx",
                     "WI-7.5.1-04 - EQUIPMENT CLEANING AND MAINTENANCE.docx",
                     "standards-log.xlsx",
                     "controlled-standards-list.csv"):
            check("fixture built: %s" % name, os.path.isfile(os.path.join(work, name)))
        test_defects(work)
        test_clean(work)
        test_revision(work)
        test_pillar(work)
        test_standards_log(work)
        test_other_input(work)
    finally:
        if args.keep:
            print("\nkept: %s" % work)
        else:
            shutil.rmtree(work, ignore_errors=True)

    print("\n%d passed, %d failed" % (len(PASSED), len(FAILED)))
    if FAILED:
        for f in FAILED:
            print("  FAILED: %s" % f)
        sys.exit(1)
    print("all assertions passed")


if __name__ == "__main__":
    main()
