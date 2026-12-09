#!/usr/bin/env python3
"""Assert the whole pipeline still finds the defects planted in the fixture.

    python3 examples/selftest.py [--keep]

Builds the fixture SOP (make_fixture.py), runs extract -> map -> screen, and
asserts the baseline in expected-findings.md: every planted defect visible,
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
    check("SKILL.md has frontmatter name", "name: sop-standards-review" in skill_md)
    check("SKILL.md has a description", "description:" in skill_md)
    for ref in ("applicability-map", "iso13485-2016", "iso14971-2019", "us-qmsr",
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
