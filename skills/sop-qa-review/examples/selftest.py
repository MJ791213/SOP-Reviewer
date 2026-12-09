#!/usr/bin/env python3
"""Assert the whole pipeline still finds the defects planted in the fixture.

    python3 examples/selftest.py [--keep]

Builds the fixture SOPs (make_fixture.py), runs extract -> map -> screen, and
asserts the baseline in expected-findings.md: the header, footer and revision
history checks finding every planted document-control defect and raising no
false ones, every planted defect visible,
the source file untouched, the scripts refusing rather than guessing on bad
input, and the data files internally consistent.

It tests the mechanics, not the judgement. It cannot tell you whether a review
reads well - only whether the evidence a good review needs is still there.

Exits non-zero on the first failure.
"""
import argparse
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
    else:
        FAILED.append("%s%s" % (name, (" - " + detail) if detail else ""))
        print("FAIL  %s%s" % (name, (" - " + detail) if detail else ""))
        return False
    return True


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


def req_row(coverage, req_id):
    for r in coverage["requirements"]:
        if r["id"] == req_id:
            return r
    return None


def test_data_files():
    """The requirement files and the subject map have to agree with each other."""
    tmap = json.load(open(os.path.join(SKILL, "assets", "sop-type-map.json")))
    type_ids = {t["id"] for t in tmap["types"]}
    check("subject map: 2 or more subjects", len(type_ids) >= 2)
    check("subject map: ids unique", len(type_ids) == len(tmap["types"]))

    req_dir = os.path.join(SKILL, "assets", "requirements")
    files = sorted(f for f in os.listdir(req_dir) if f.endswith(".json"))
    check("requirement files present", len(files) >= 5, str(files))
    all_sets = set()
    for f in files:
        d = json.load(open(os.path.join(req_dir, f)))
        set_id = d["set_id"]
        all_sets.add(set_id)
        check("%s: file name matches set_id" % f, set_id == os.path.splitext(f)[0])
        ids = [r["id"] for r in d["requirements"]]
        check("%s: requirement ids unique" % f, len(ids) == len(set(ids)))
        for r in d["requirements"]:
            for key in ("id", "clause", "name", "intent", "keywords", "ask"):
                if not check("%s: %s has %s" % (f, r["id"], key), key in r and r[key]):
                    break
            bad = [t for t in r.get("sop_types", []) if t not in type_ids]
            check("%s: %s sop_types are real subjects" % (f, r["id"]), not bad, str(bad))
            short = [k for k in r["keywords"] if len(k) < 3]
            check("%s: %s keywords usable" % (f, r["id"]), not short, str(short))

    # Every set a subject asks for must exist as a file.
    for t in tmap["types"]:
        missing = [s for s in t["requirement_sets"] if s not in all_sets]
        check("subject %s: requirement sets exist" % t["id"], not missing, str(missing))
        check("subject %s: has watch_for" % t["id"], bool(t.get("watch_for")))
        check("subject %s: has iso13485 clauses" % t["id"], bool(t["iso13485_clauses"]))
    for s in tmap["always"]["requirement_sets"]:
        check("always-on set %s exists" % s, s in all_sets)

    # ISO 13485 coverage: the clauses the subjects name must be in the file.
    iso = json.load(open(os.path.join(req_dir, "iso13485-2016.json")))
    clauses = {r["clause"] for r in iso["requirements"]}
    check("ISO 13485 file covers clauses 4-8", len(clauses) >= 60, str(len(clauses)))
    for t in tmap["types"]:
        missing = [c for c in t["iso13485_clauses"] if c not in clauses]
        check("subject %s: its ISO 13485 clauses are in the file" % t["id"],
              not missing, str(missing))
    for c in tmap["always"]["iso13485_clauses"]:
        check("always-on clause %s is in the file" % c, c in clauses)


def test_skill_files():
    skill_md = open(os.path.join(SKILL, "SKILL.md")).read()
    check("SKILL.md has frontmatter name", "name: sop-qa-review" in skill_md)
    check("SKILL.md has a description", "description:" in skill_md)
    for ref in ("document-control-checks", "applicability-map", "iso13485-2016", "iso14971-2019", "us-qmsr",
                "eu-ivdr-mdr", "iec-ich-imdrf", "ivd-and-lab-standards",
                "regulatory-currency", "sop-quality-criteria", "output-format"):
        path = os.path.join(SKILL, "references", ref + ".md")
        check("reference %s.md exists" % ref, os.path.isfile(path))
        check("SKILL.md names %s.md" % ref, ref + ".md" in skill_md)


def test_running_lines():
    """The PDF header/footer detector, on synthetic pages."""
    sys.path.insert(0, SCRIPTS)
    from extract_sop import running_lines

    pages = ["QSP-0042 Rev. 3\nbody one\nPage 1 of 3",
             "QSP-0042 Rev. 3\nbody two\nPage 2 of 3",
             "QSP-0042 Rev. 3\nbody three\nPage 3 of 3"]
    head, foot = running_lines(pages)
    check("pdf: repeated header line found", any("QSP-0042" in h for h in head), str(head))
    check("pdf: page-number footer family found", any("Page" in f for f in foot), str(foot))
    check("pdf: body text is not treated as running", not any("body" in h for h in head + foot))
    check("pdf: single page has no running lines", running_lines(["only one page"]) == ([], []))


def control(extract):
    return {c["id"]: c for c in extract["document_control"]["checks"]}


def test_document_control(work):
    """Header, footer and revision history checks on the two control fixtures."""
    sys.path.insert(0, SCRIPTS)
    from doc_control import parse_date

    import datetime
    check("dates: ISO", parse_date("2025-06-30") == (datetime.date(2025, 6, 30), False))
    check("dates: 12-Mar-2023", parse_date("12-Mar-2023") == (datetime.date(2023, 3, 12), False))
    check("dates: March 12, 2023", parse_date("March 12, 2023")[0] == datetime.date(2023, 3, 12))
    check("dates: 25/12/2024 read day-first", parse_date("25/12/2024") ==
          (datetime.date(2024, 12, 25), False))
    check("dates: 03/04/2021 flagged ambiguous", parse_date("03/04/2021")[1] is True)
    check("dates: 'Pending approval' is not a date", parse_date("Pending approval")[0] is None)

    # ------------------------------------------------ QSP-0043: every defect
    out = os.path.join(work, "c43")
    run([os.path.join(SCRIPTS, "extract_sop.py"),
         os.path.join(work, "QSP-0043_Training_Rev4.docx"), "--out", out,
         "--today", "2026-12-09"])
    c = control(json.load(open(os.path.join(out, "extract.json"))))
    expect = {
        "HDR-1": "PASS", "HDR-2": "FAIL", "HDR-3": "FAIL", "HDR-3b": "FAIL",
        "HDR-4": "PASS", "HDR-5": "FAIL", "HDR-6": "FAIL", "HDR-7": "PASS",
        "FTR-1": "PASS", "FTR-2": "REVIEW", "FTR-3": "REVIEW", "FTR-4": "FAIL",
        "REV-1": "PASS", "REV-2": "PASS", "REV-3": "FAIL", "REV-4": "PASS",
        "REV-5": "FAIL", "REV-6": "PASS", "REV-7": "REVIEW", "REV-8": "FAIL",
        "REV-9": "FAIL", "REV-10": "FAIL",
    }
    for cid, result in expect.items():
        got = c.get(cid, {}).get("result")
        check("control QSP-0043: %s is %s" % (cid, result), got == result,
              "%s: %s" % (got, c.get(cid)))
    check("control QSP-0043: both header ids quoted",
          "QSP-0034" in str(c["HDR-2"]) and "QSP-0043" in str(c["HDR-2"]))
    check("control QSP-0043: first-page header title named",
          "Equipment Calibration" in str(c["HDR-3"]["evidence"]))
    check("control QSP-0043: header Rev 4 vs latest Rev 3",
          c["HDR-5"].get("header_revision") == "4" and c["HDR-5"].get("history_latest") == "3",
          str(c["HDR-5"]))
    check("control QSP-0043: latest is the highest revision, not the last row",
          c["HDR-5"].get("history_latest") == "3")
    check("control QSP-0043: typed page number quoted", "Page 1 of 3" in c["HDR-6"]["note"])
    check("control QSP-0043: footer revision conflict named",
          "footer ['3']" in c["FTR-4"]["note"], c["FTR-4"].get("note"))
    note5 = c["REV-5"]["note"]
    check("control QSP-0043: date before an earlier revision", "before Rev 1" in note5, note5)
    check("control QSP-0043: future date against --today", "after today (2026-12-09)" in note5,
          note5)
    check("control QSP-0043: ambiguous date flagged", "03/04/2021" in note5 and
          "day/month" in note5, note5)
    check("control QSP-0043: vague description quoted", "Updated." in str(c["REV-7"]), str(c["REV-7"]))
    check("control QSP-0043: missing section 7.3 named", "7.3" in str(c["REV-9"]["evidence"]))
    ex43 = json.load(open(os.path.join(out, "extract.json")))
    claims = ex43["document_control"]["latest_entry_claims"]
    check("control QSP-0043: latest claim listed for the body check",
          claims and claims[0]["sections_cited"] == ["7.3"]
          and claims[0]["sections_exist"] is False, str(claims))

    # ------------------------------------- QSP-0044: correct, awkwardly written
    out = os.path.join(work, "c44")
    run([os.path.join(SCRIPTS, "extract_sop.py"),
         os.path.join(work, "QSP-0044_Internal_Audit_Rev2.docx"), "--out", out,
         "--today", "2026-12-09"])
    ex44 = json.load(open(os.path.join(out, "extract.json")))
    c = control(ex44)
    fails = [k for k, v in c.items() if v["result"] == "FAIL"]
    check("control QSP-0044: no false FAIL", not fails,
          str({k: c[k] for k in fails}))
    check("control QSP-0044: bare header revision corroborated",
          c["HDR-4"]["result"] == "PASS" and c["HDR-4"].get("confidence") == "inferred-corroborated",
          str(c["HDR-4"]))
    check("control QSP-0044: page-field cell '1' not read as the revision",
          ex44["document"]["revision"] == "2", str(ex44["document"]))
    check("control QSP-0044: template 'Rev 5' not read as the document revision",
          ex44["document"]["revision"] != "5")
    check("control QSP-0044: template id not read as a second document id",
          c["HDR-2"]["result"] == "PASS", str(c["HDR-2"]))
    check("control QSP-0044: PAGE/NUMPAGES fields recognised", c["HDR-6"]["result"] == "PASS",
          str(c["HDR-6"]))
    check("control QSP-0044: controlled-copy statement found", c["FTR-2"]["result"] == "PASS")
    check("control QSP-0044: template id found", c["FTR-3"]["result"] == "PASS" and
          "FRM-0001" in str(c["FTR-3"]["evidence"]))
    check("control QSP-0044: 'Change Order' column recognised", c["REV-8"]["result"] == "PASS",
          str(c["REV-8"]))
    check("control QSP-0044: 12-Mar-2023 read", c["REV-5"]["result"] == "PASS", str(c["REV-5"]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep", action="store_true", help="keep the generated files")
    args = ap.parse_args()

    work = tempfile.mkdtemp(prefix="sop-selftest-")
    try:
        test_data_files()
        test_skill_files()
        test_running_lines()

        # ---------------------------------------------------------------- build
        run([os.path.join(HERE, "make_fixture.py"), "--out", work])
        sop = os.path.join(work, "QSP-0042_Risk_Management_Rev3.docx")
        check("fixture built", os.path.isfile(sop))
        before = sha(sop)

        # -------------------------------------------------------------- extract
        run([os.path.join(SCRIPTS, "extract_sop.py"), sop, "--out", work])
        ex = json.load(open(os.path.join(work, "extract.json")))
        doc = ex["document"]
        check("extract: document id from the header", doc["doc_id"] == "QSP-0042",
              str(doc["doc_id"]))
        check("extract: revision from the header", doc["revision"] == "3", str(doc["revision"]))
        check("extract: revision is labelled, not inferred",
              doc["revision_confidence"] == "labelled", doc["revision_confidence"])
        check("extract: title read", "Risk Management" in (doc["title"] or ""), str(doc["title"]))
        check("extract: effective date from the footer",
              (doc["effective_date"] or "").startswith("2025-12"), str(doc["effective_date"]))

        c = control(ex)
        check("control QSP-0042: no FAIL on a correctly controlled document",
              not [k for k, v in c.items() if v["result"] == "FAIL"],
              str({k: v for k, v in c.items() if v["result"] == "FAIL"}))
        check("control QSP-0042: header revision = latest entry",
              c["HDR-5"]["result"] == "PASS" and c["HDR-5"].get("exact_match") is True)
        check("control QSP-0042: missing page fields is REVIEW, not PASS",
              c["HDR-6"]["result"] == "REVIEW", str(c["HDR-6"]))
        check("control QSP-0042: DCR on latest entry", c["REV-8"]["result"] == "PASS")
        check("control QSP-0042: claim cites §5.4, which exists",
              ex["document_control"]["latest_entry_claims"][0]["sections_exist"] is True)

        parts = ex["canonical_parts"]
        for part in ("purpose", "scope", "definitions", "responsibilities", "procedure",
                     "records", "references", "revision_history"):
            check("extract: %s section found" % part, parts[part]["found"])
        check("extract: training section correctly absent", not parts["training"]["found"])

        cites = " | ".join(c["citation"] for c in ex["citations"])
        check("extract: ISO 14971:2007 cited", "14971:2007" in cites.replace(" ", ""), cites)
        check("extract: ISO 13485:2003 cited", "13485:2003" in cites.replace(" ", ""), cites)
        check("extract: 21 CFR 820 cited", "CFR" in cites, cites)
        editions = {c["edition"] for c in ex["citations"] if c["edition"]}
        check("extract: editions parsed from citations",
              {"2007", "2003"} <= editions, str(editions))

        vague = {v["term"] for v in ex["vague_terms"]}
        check("extract: 'periodically' flagged", "periodically" in vague, str(vague))
        check("extract: 'at the discretion' flagged", "at the discretion" in vague, str(vague))
        check("extract: placeholder TBD found",
              any(p["value"].upper() == "TBD" for p in ex["placeholders"]),
              str(ex["placeholders"]))

        counts = ex["normative"]["counts"]
        check("extract: shall statements counted", counts["shall"] >= 10, str(counts))
        check("extract: the planted 'should' counted", counts["should"] >= 1, str(counts))
        shoulds = [s for s in ex["normative"]["statements"]
                   if " should " in s["text"].lower()]
        check("extract: the 'should' sentence is locatable with its section",
              any("Hazards should be identified" in s["text"] for s in shoulds), str(shoulds))

        roles = {r["value"] for r in ex["roles"]}
        check("extract: roles found", {"Regulatory Affairs Director", "Quality Assurance Manager",
                                       "Project Manager"} <= roles, str(roles))
        refs = {r["value"] for r in ex["internal_refs"]}
        check("extract: forms and referenced SOPs found",
              any("FRM-0101" in r for r in refs) and any("QSP-0004" in r for r in refs),
              str(refs))
        check("extract: retention sentence captured with TBD",
              any("TBD" in (r.get("sentence") or "") for r in ex["retention_statements"]),
              str(ex["retention_statements"]))
        check("extract: top topic signal is risk management",
              ex["topic_signals"][0]["type_id"] == "risk-management",
              str(ex["topic_signals"][:2]))
        check("extract: source file not modified", sha(sop) == before)

        # ------------------------------------------------------------------ map
        run([os.path.join(SCRIPTS, "map_standards.py"), "--extract",
             os.path.join(work, "extract.json"), "--out", work])
        ap_json = json.load(open(os.path.join(work, "applicability.json")))
        cls = ap_json["classification"]
        check("map: subject classified as risk management", cls["chosen"] == ["risk-management"],
              str(cls["chosen"]))
        check("map: confidence reported as high", cls["confidence"] == "high", cls["confidence"])
        check("map: US market inferred from the 21 CFR citation",
              "us" in ap_json["context"]["markets"], str(ap_json["context"]))
        check("map: market source says it was inferred",
              "inferred" in ap_json["context"]["markets_source"])
        check("map: a note warns that markets were not given",
              any("markets were not given" in n.lower() for n in ap_json["notes"]),
              str(ap_json["notes"]))
        cond = {c["id"]: c for c in ap_json["conditional"]}
        check("map: QMSR applies", cond["qmsr"]["status"] == "applies", str(cond["qmsr"]))
        check("map: Part 11 left to confirm", cond["part11"]["status"] == "confirm")
        check("map: IVDR left to confirm", cond["ivdr"]["status"] == "confirm")
        plan = {p["set_id"] for p in ap_json["screen_plan"]}
        check("map: plan holds ISO 13485, ISO 14971, SOP structure and QMSR",
              {"iso13485-2016", "iso14971-2019", "sop-structure", "qmsr-21cfr820"} <= plan,
              str(plan))
        check("map: subject watch_for carried through",
              "effectiveness" in ap_json["primary"][0]["watch_for"].lower())
        check("map: always-on ISO 13485 clauses in the plan",
              {"4.2.4", "4.2.5", "6.2"} <= set(
                  next(p for p in ap_json["screen_plan"]
                       if p["set_id"] == "iso13485-2016")["clauses"]))

        # --------------------------------------------------------------- screen
        run([os.path.join(SCRIPTS, "screen_coverage.py"), "--extract",
             os.path.join(work, "extract.json"), "--applicability",
             os.path.join(work, "applicability.json"), "--out", work])
        cov = json.load(open(os.path.join(work, "coverage.json")))
        check("screen: requirements screened", cov["screened"] >= 50, str(cov["screened"]))
        check("screen: counts add up",
              sum(cov["counts"].values()) == cov["screened"], str(cov["counts"]))

        # The planted ISO 14971 gaps must be visible as no-match.
        for req_id, label in (("14971-7.1", "risk control option hierarchy"),
                              ("14971-8", "overall residual risk"),
                              ("14971-10.1", "production and post-production system"),
                              ("14971-10.2", "information collection"),
                              ("14971-10.3", "information review"),
                              ("14971-7.5", "risks from risk controls"),
                              ("14971-7.6", "completeness of risk control")):
            row = req_row(cov, req_id)
            if check("screen: %s (%s) is in the coverage" % (req_id, label), row is not None):
                # A planted gap must never come back as evidence. Most come back
                # as no match at all; one or two match a word the SOP uses for a
                # neighbouring requirement, and `weak` is the honest answer there.
                check("screen: %s (%s) does not read as addressed" % (req_id, label),
                      row["screen"] in ("none", "weak"), row["screen"])
        planted = ["14971-7.1", "14971-7.4", "14971-7.5", "14971-7.6",
                   "14971-10.1", "14971-10.3"]
        check("screen: the clearest planted gaps come back as no match at all",
              all(req_row(cov, r)["screen"] == "none" for r in planted),
              str({r: req_row(cov, r)["screen"] for r in planted}))

        # The trap: a mention is not compliance. 7.2 looks answered and is not.
        row = req_row(cov, "14971-7.2")
        check("screen: 14971-7.2 screens as evidence even though it is half met",
              row and row["screen"] == "evidence", str(row and row["screen"]))
        check("screen: 14971-7.2 quotes the verification sentence first, not a definition",
              row and "implementation of each risk control" in row["evidence"][0]["sentence"].lower(),
              str(row and row["evidence"]))
        check("screen: 14971-7.2 evidence comes from the risk control section",
              row and "5.4" in row["evidence"][0]["section"],
              str(row and row["evidence"][0]["section"]))

        row = req_row(cov, "14971-4.4")
        check("screen: 14971-4.4 (plan contents) has partial evidence",
              row and row["screen"] in ("evidence", "weak"), str(row and row["screen"]))

        check("screen: a documented-procedure gap is flagged",
              "14971-10.1" in cov["procedure_gaps"], str(cov["procedure_gaps"]))
        aside = {r["id"] for r in cov["set_aside"]}
        check("screen: QMSR labelling and reporting parts set aside, not screened",
              {"820.45", "803"} <= aside, str(aside))
        check("screen: set-aside rows say which subjects they belong to",
              all(r["applies_to_subjects"] for r in cov["set_aside"]))
        check("screen: the reminder that a screen is not a verdict is in the output",
              "not a verdict" in cov["reminder"])
        check("screen: every row carries its set and why it applies",
              all(r.get("set_id") and r.get("why_applicable") for r in cov["requirements"]))
        check("screen: a generic single keyword alone never reads as evidence",
              all(r["screen"] != "evidence" for r in cov["requirements"]
                  if r["strong_signal_count"] == 0))

        # ------------------------------------------- a different context routes differently
        run([os.path.join(SCRIPTS, "map_standards.py"), "--extract",
             os.path.join(work, "extract.json"), "--out", work,
             "--markets", "eu", "--product", "device", "--laboratory"])
        ap2 = json.load(open(os.path.join(work, "applicability.json")))
        c2 = {c["id"]: c for c in ap2["conditional"]}
        check("map: EU + device routes to MDR", c2["mdr"]["status"] == "applies", str(c2["mdr"]))
        check("map: EU + device excludes IVDR", c2["ivdr"]["status"] == "excluded",
              str(c2["ivdr"]))
        check("map: US excluded when not listed", c2["qmsr"]["status"] == "excluded",
              str(c2["qmsr"]))
        check("map: --laboratory brings in ISO 15189",
              c2["iso15189"]["status"] == "applies")
        check("map: excluded conditions carry a reason",
              all(c["basis"] for c in ap2["conditional"] if c["status"] == "excluded"))

        run([os.path.join(SCRIPTS, "map_standards.py"), "--extract",
             os.path.join(work, "extract.json"), "--out", work,
             "--type", "document-record-control", "--type", "capa"])
        ap3 = json.load(open(os.path.join(work, "applicability.json")))
        check("map: two subjects accepted", len(ap3["classification"]["chosen"]) == 2,
              str(ap3["classification"]["chosen"]))
        iso_clauses = next(p for p in ap3["screen_plan"]
                           if p["set_id"] == "iso13485-2016")["clauses"]
        check("map: both subjects' clauses are in the plan",
              {"4.2.1", "8.5.2", "8.5.3"} <= set(iso_clauses), str(iso_clauses))
        check("map: given subject reports its confidence as 'given'",
              ap3["classification"]["confidence"] == "given")

        # ------------------------------------------------- refuse, do not guess
        proc = run([os.path.join(SCRIPTS, "map_standards.py"), "--extract",
                    os.path.join(work, "extract.json"), "--out", work,
                    "--type", "not-a-real-subject"], expect_fail=True)
        check("map: unknown subject is refused", proc.returncode != 0)
        check("map: refusal lists the known subjects", "risk-management" in proc.stderr)

        proc = run([os.path.join(SCRIPTS, "extract_sop.py"),
                    os.path.join(work, "nope.docx"), "--out", work], expect_fail=True)
        check("extract: missing file is refused", proc.returncode != 0)

        txt = os.path.join(work, "notes.rtf")
        open(txt, "w").write("not a document")
        proc = run([os.path.join(SCRIPTS, "extract_sop.py"), txt, "--out", work],
                   expect_fail=True)
        check("extract: unsupported file type is refused", proc.returncode != 0)
        check("extract: refusal names the supported types",
              ".docx" in proc.stderr and ".md" in proc.stderr, proc.stderr)

        # --------------------------------------------- markdown / text input
        md = os.path.join(work, "SOP-0099_MDR_Reporting.md")
        open(md, "w").write(
            "## 1.0 Purpose and Scope\n\n"
            "This procedure defines how events are assessed for reportability under "
            "21 CFR Part 803.\n\n"
            "## 2.0 Responsibilities\n\n"
            "| Activity | Regulatory | Quality |\n|---|---|---|\n"
            "| Assess reportability | Accountable | Responsible |\n\n"
            "## 3.0 Reportability\n\n"
            "3.1 Assess whether the device **may have caused or contributed** to a death.\n\n"
            "3.2 Escalate promptly to Regulatory.\n\n"
            "## 4.0 Position\n\n"
            "| Measure | Value |\n|---|---|\n"
            "| MDRs filed | Pending verification |\n\n"
            "[NEEDS INFORMATION: What are the verified MDR counts, and what period "
            "do those figures cover? (position)]\n\n"
            "## 5.0 Revision History\n\n"
            "| Rev | Date |\n|---|---|\n| Draft | Pending approval |\n")
        run([os.path.join(SCRIPTS, "extract_sop.py"), md, "--out", work])
        mx = json.load(open(os.path.join(work, "extract.json")))
        check("markdown: read as markdown", mx["format"] == "markdown", mx["format"])
        check("markdown: headings become numbered sections",
              [s["number"] for s in mx["sections"] if s["number"]] ==
              ["1.0", "2.0", "3.0", "4.0", "5.0"],
              str([s["number"] for s in mx["sections"]]))
        check("markdown: tables read as tables, not prose",
              any(s["tables"] and s["tables"][0][0][0] == "Activity" for s in mx["sections"]),
              str([s["tables"] for s in mx["sections"]][:3]))
        check("markdown: bold markup stripped from quoted text",
              "**" not in " ".join(s["text"] for s in mx["sections"]))
        check("markdown: document id taken from the file name",
              mx["document"]["doc_id"] == "SOP-0099", str(mx["document"]["doc_ids"]))
        check("markdown: file name named as the id's source",
              bool(mx["document"]["doc_ids"])
              and mx["document"]["doc_ids"][0]["found_in"] == "file name",
              str(mx["document"]["doc_ids"]))
        check("markdown: warns that header and approval cannot be checked",
              any("no page header" in w for w in mx["warnings"]), str(mx["warnings"]))
        ph = {p["value"].lower() for p in mx["placeholders"]}
        check("markdown: [NEEDS INFORMATION: ...] caught as a placeholder",
              any(v.startswith("[needs information") for v in ph), str(ph))
        check("markdown: 'Pending verification' caught as a placeholder",
              "pending verification" in ph, str(ph))
        check("markdown: 'Pending approval' caught as a placeholder",
              "pending approval" in ph, str(ph))
        check("normative: 'may have caused or contributed' is not counted as permission",
              mx["normative"]["counts"]["may"] == 0, str(mx["normative"]["counts"]))
        check("vague: 'promptly' flagged", any(v["term"] == "promptly"
                                               for v in mx["vague_terms"]))

        c = control(mx)
        hf = [k for k in c if k.startswith(("HDR", "FTR"))]
        check("markdown: every header/footer check is REVIEW, never PASS",
              hf and all(c[k]["result"] == "REVIEW" for k in hf),
              str({k: c[k]["result"] for k in hf}))
        check("markdown: revision history still checked from the body",
              c["REV-1"]["result"] == "PASS", str(c["REV-1"]))
        check("markdown: 'Draft' is not a revision", c["REV-3"]["result"] == "FAIL",
              str(c["REV-3"]))
        check("markdown: 'Pending approval' is not a date", c["REV-5"]["result"] == "FAIL",
              str(c["REV-5"]))
        check("markdown: draft latest entry cannot be approved",
              c["REV-6"]["result"] == "FAIL", str(c["REV-6"]))

        test_document_control(work)

        check("source file still untouched at the end", sha(sop) == before)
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
