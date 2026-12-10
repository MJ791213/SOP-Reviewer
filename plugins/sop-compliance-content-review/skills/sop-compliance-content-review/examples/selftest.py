#!/usr/bin/env python3
"""Assert the whole pipeline still finds the defects planted in the fixture.

    python3 examples/selftest.py [--keep]

Builds the fixture SOP (make_fixture.py), runs extract -> map -> screen ->
citations, and asserts the baseline in expected-findings.md: every planted
defect visible, the device-type layer routed by subject, the source file
untouched, the scripts refusing rather than guessing on bad input, and the
data files internally consistent.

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
    front = skill_md.split("---")[1]
    check("SKILL.md: name is sop-compliance-content-review",
          "name: sop-compliance-content-review\n" in front)
    desc = [l for l in front.splitlines() if l.startswith("description:")]
    check("SKILL.md has a description", bool(desc))
    if desc:
        text = desc[0][len("description:"):].strip().strip('"')
        check("SKILL.md: description fits the 1024-character upload limit",
              len(text) <= 1024, str(len(text)))
    for ref in ("applicability-map", "device-types", "universal-sop-drafting", "iso13485-2016",
                "iso14971-2019", "us-qmsr", "eu-ivdr-mdr", "iec-ich-imdrf",
                "ivd-and-lab-standards", "regulatory-currency", "sop-quality-criteria",
                "output-format"):
        path = os.path.join(SKILL, "references", ref + ".md")
        check("reference %s.md exists" % ref, os.path.isfile(path))
        check("SKILL.md names %s.md" % ref, ref + ".md" in skill_md)
    for script in ("extract_sop.py", "map_standards.py", "screen_coverage.py",
                   "check_citations.py"):
        check("script %s exists" % script, os.path.isfile(os.path.join(SCRIPTS, script)))
        check("SKILL.md names %s" % script, script in skill_md)
    check("no document-control script in this plugin",
          not os.path.exists(os.path.join(SCRIPTS, "doc_control.py")))
    check("SKILL.md points to sop-qa-review for document control", "sop-qa-review" in skill_md)

    reg = json.load(open(os.path.join(SKILL, "assets", "standards-register.json")))
    des = [e["designation"] for e in reg["entries"]]
    check("register: designations unique", len(des) == len(set(des)))
    check("register: every row has a confidence",
          all(e.get("confidence") in ("High", "Medium", "Unverified") for e in reg["entries"]))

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


def test_device_types():
    """The device-type modules have to agree with the subject map."""
    tmap = json.load(open(os.path.join(SKILL, "assets", "sop-type-map.json")))
    type_ids = {t["id"] for t in tmap["types"]}
    mods = json.load(open(os.path.join(SKILL, "assets", "device-type-modules.json")))
    ids = [m["id"] for m in mods["modules"]]
    check("device types: eight modules", len(ids) == 8, str(ids))
    check("device types: ids unique", len(ids) == len(set(ids)))
    check("device types: the kinds the skill promises are present",
          {"ivd", "active", "software", "patient-contact", "sterile", "implantable",
           "reusable", "combination"} == set(ids), str(ids))
    covered = set()
    for m in mods["modules"]:
        for key in ("name", "applies_when", "keywords", "standards", "regulations", "by_subject"):
            check("device type %s: has %s" % (m["id"], key), bool(m.get(key)))
        bad = [k for k in list(m["by_subject"]) + m["usually_not_relevant_to"]
               if k not in type_ids]
        check("device type %s: subjects are real subjects" % m["id"], not bad, str(bad))
        both = set(m["by_subject"]) & set(m["usually_not_relevant_to"])
        check("device type %s: a subject is not both relevant and not relevant" % m["id"],
              not both, str(both))
        check("device type %s: every expectation is a sentence" % m["id"],
              all(isinstance(e, str) and len(e) > 20
                  for v in m["by_subject"].values() for e in v))
        check("device type %s: keywords are lower case" % m["id"],
              all(k == k.lower() for k in m["keywords"]))
        covered |= set(m["by_subject"])
    for subject in ("design-control", "risk-management", "change-control",
                    "production-process-control", "labeling-udi", "supplier-control",
                    "complaint-handling", "identification-traceability"):
        n = sum(1 for m in mods["modules"] if subject in m["by_subject"])
        check("device types: %s is covered by 3 or more device types" % subject, n >= 3, str(n))
    doc = open(os.path.join(SKILL, "references", "device-types.md")).read()
    for i in ids:
        check("device-types.md names `%s`" % i, "`%s`" % i in doc)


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
        test_device_types()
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

        check("extract: no document-control checks in this plugin",
              "document_control" not in ex)

        con = ex["consistency"]
        a_conf = con["approval_conflicts"]
        check("consistency: the planted approval conflict is a candidate",
              len(a_conf) == 1 and {"Regulatory Affairs Director", "Quality Assurance Manager"}
              == set(a_conf[0]["a"]["roles"]) | set(a_conf[0]["b"]["roles"]), str(a_conf))
        check("consistency: forms used and not listed in References",
              {"FRM-0101", "FRM-0102"} <= {m["document"] for m in con["cited_not_listed"]},
              str(con["cited_not_listed"]))
        check("consistency: the scan calls its output candidates",
              "candidate" in con["note"].lower())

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
        check("map: a generic SOP is mapped for devices and IVDs alike",
              ap_json["context"]["product"] == "both", str(ap_json["context"]))

        dt = ap_json["device_types"]
        check("device types: universal by default", dt["mode"].startswith("universal"),
              dt["mode"])
        dmods = {m["id"]: m for m in dt["modules"]}
        check("device types: all eight listed", len(dmods) == 8, str(sorted(dmods)))
        for i in ("ivd", "active", "software", "patient-contact", "reusable"):
            check("device types: %s is relevant to risk management" % i,
                  dmods[i]["relevance"] == "relevant" and dmods[i]["expectations"],
                  str(dmods[i]["relevance"]))
        check("device types: expectations name their subject",
              all(e["subject"] == "risk-management"
                  for m in dmods.values() for e in m["expectations"]))
        check("device types: sterile has nothing specific for risk management",
              dmods["sterile"]["relevance"] == "no specific expectation listed"
              and not dmods["sterile"]["expectations"], str(dmods["sterile"]["relevance"]))
        check("device types: a type the SOP never mentions is reported as not mentioned",
              dmods["active"]["mentioned_in_sop"] is False, str(dmods["active"]["mentions"]))
        check("device types: the output says a mention is not coverage",
              "not coverage" in dt["note"])
        check("device types: each module carries its standards and regulations",
              all(m["standards"] and m["regulations"] for m in dmods.values()))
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

        # --------------------------------------------------- device-type routing
        run([os.path.join(SCRIPTS, "map_standards.py"), "--extract",
             os.path.join(work, "extract.json"), "--out", work,
             "--type", "change-control", "--markets", "us,eu"])
        ap4 = json.load(open(os.path.join(work, "applicability.json")))
        d4 = {m["id"]: m for m in ap4["device_types"]["modules"]}
        for i in ("ivd", "active", "software", "patient-contact", "sterile", "combination"):
            check("device types: change control owes %s something" % i,
                  d4[i]["relevance"] == "relevant", str(d4[i]["relevance"]))
        check("device types: sterile change control asks for a requalification assessment",
              any("requalification" in e["expectation"] for e in d4["sterile"]["expectations"]))
        c4 = {c["id"]: c for c in ap4["conditional"]}
        check("map: a generic SOP for US and EU gets QMSR, IVDR and MDR",
              all(c4[k]["status"] == "applies" for k in ("qmsr", "ivdr", "mdr")),
              str({k: c4[k]["status"] for k in ("qmsr", "ivdr", "mdr")}))

        run([os.path.join(SCRIPTS, "map_standards.py"), "--extract",
             os.path.join(work, "extract.json"), "--out", work,
             "--type", "sterilization", "--device-types", "sterile,software"])
        ap5 = json.load(open(os.path.join(work, "applicability.json")))
        d5 = {m["id"]: m for m in ap5["device_types"]["modules"]}
        check("device types: only the selected types are listed",
              set(d5) == {"sterile", "software"}, str(sorted(d5)))
        check("device types: software is 'usually not relevant' to a sterilization SOP",
              d5["software"]["relevance"] == "usually not relevant", d5["software"]["relevance"])
        check("device types: selection sets the product to device",
              ap5["context"]["product"] == "device", str(ap5["context"]["product"]))

        run([os.path.join(SCRIPTS, "map_standards.py"), "--extract",
             os.path.join(work, "extract.json"), "--out", work, "--device-types", "none"])
        ap6 = json.load(open(os.path.join(work, "applicability.json")))
        check("device types: 'none' lists no device type",
              ap6["device_types"]["modules"] == [] and ap6["device_types"]["mode"] == "none")

        proc = run([os.path.join(SCRIPTS, "map_standards.py"), "--extract",
                    os.path.join(work, "extract.json"), "--out", work,
                    "--device-types", "sterile,hovercraft"], expect_fail=True)
        check("device types: an unknown device type is refused", proc.returncode != 0)
        check("device types: the refusal lists the known types", "implantable" in proc.stderr,
              proc.stderr)
        proc = run([os.path.join(SCRIPTS, "map_standards.py"), "--list-device-types"])
        check("device types: --list-device-types prints all eight",
              len([l for l in proc.stdout.splitlines() if l.strip()]) == 8, proc.stdout)

        # ------------------------------------------------------------ citations
        run([os.path.join(SCRIPTS, "extract_sop.py"), sop, "--out", work])
        proc = run([os.path.join(SCRIPTS, "check_citations.py"), "--extract",
                    os.path.join(work, "extract.json"), "--out", work])
        ci = json.load(open(os.path.join(work, "citations.json")))
        rows = {(r["designation"], r["edition_cited"]): r for r in ci["citations"]}
        check("citations: ISO 14971:2007 differs from the register's 2019",
              rows.get(("ISO 14971", "2007"), {}).get("result") == "EDITION DIFFERS",
              str(rows.get(("ISO 14971", "2007"))))
        check("citations: ISO 13485:2003 differs from the register's 2016",
              rows.get(("ISO 13485", "2003"), {}).get("result") == "EDITION DIFFERS")
        check("citations: register-based results ask to confirm",
              all("confirm" in r["basis"] for r in ci["citations"] if r["basis"] != "none"),
              str([r["basis"] for r in ci["citations"]]))
        check("citations: says no controlled list was used",
              "skill register only" in proc.stdout and not ci["controlled_list"]["used"])
        check("citations: 'Quality System Regulation' and 'QSR' are retired wording",
              {"Quality System Regulation", "QSR"} <= {w["term"] for w in ci["retired_wording"]},
              str(ci["retired_wording"]))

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

        check("markdown: no document-control checks in this plugin",
              "document_control" not in mx)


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
