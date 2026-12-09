#!/usr/bin/env python3
"""Pre-screen the SOP against each applicable requirement and collect evidence.

Usage:
    python3 screen_coverage.py --extract <dir>/extract.json \
        --applicability <dir>/applicability.json --out <dir> [--all-evidence]

Writes coverage.json: one row per applicable requirement, with

  screen        evidence | weak | none  -- what the keyword screen found.
                evidence = at least two of the requirement's specific phrases
                appear (or one appears in a heading); weak = something matched
                but only loosely; none = no keyword matched at all.
  evidence      up to 3 sections and sentences that look like they address it
  signals       which of the requirement's keywords were found, and where
  set_aside     requirements this set holds that belong to another SOP subject,
                listed and not screened, so nothing disappears silently
  procedure_gap true when the requirement needs a DOCUMENTED PROCEDURE and the
                screen found nothing for it
  record_gap    true when the requirement needs RECORDS and the SOP names no
                record, form or retention anywhere

**The screen is not a verdict.** `none` means no keyword matched, which is
evidence of a gap and nothing more: a requirement can be met in words the
screen does not know. `evidence` means some sentence mentions the subject,
which is not the same as the SOP actually requiring it. Every row has to be
read and decided by the reviewer; the screen only says where to look and
stops a 70-clause review from being done from memory.

Exit status is 0 whatever the screen finds. A screen is not a pass or a fail.
"""
import argparse
import json
import os
import re
import sys

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REQ_DIR = os.path.join(SKILL_DIR, "assets", "requirements")

SENTENCE_SPLIT_RE = re.compile(r"(?<=[.;:!?])\s+(?=[A-Z0-9(])")


def sentences(text):
    return [s.strip() for s in SENTENCE_SPLIT_RE.split(text or "") if s.strip()]


def load_set(set_id):
    path = os.path.join(REQ_DIR, set_id + ".json")
    if not os.path.isfile(path):
        return None
    return json.load(open(path))


#: Words carried by almost every sentence, so they say nothing about a match.
STOPWORDS = {"the", "a", "an", "of", "and", "or", "to", "in", "for", "be", "is",
             "are", "shall", "must", "on", "by", "with", "that", "this", "its",
             "as", "at", "from", "it", "any", "each", "all", "not"}

TOKEN_RE = re.compile(r"[a-z0-9]+")

#: How many leading characters of a word have to agree for two forms of it to
#: count as the same word. Five is enough to join verify / verified /
#: verification, implement / implementation, record / recorded - the forms an
#: SOP uses where a requirement uses the infinitive - and short enough to stay
#: predictable. Words of five characters or fewer must match exactly.
STEM = 5


def stem(token):
    return token[:STEM] if len(token) > STEM else token


def significant_tokens(keyword):
    return [stem(t) for t in TOKEN_RE.findall(keyword.lower()) if t not in STOPWORDS]


def matches(keyword, sentence):
    """Does this sentence address the keyword?

    A single word has to be in the sentence. A PHRASE matches either literally
    or by having all of its significant words, compared on their first five
    letters, in the same sentence - because a
    procedure writes "the implementation of each risk control measure shall be
    verified" where the requirement says "verify the implementation". Matching
    phrases literally would miss that and report a requirement as unaddressed
    when the SOP addresses it in its own word order.
    """
    low = sentence.lower()
    if keyword.lower() in low:
        return True
    tokens = significant_tokens(keyword)
    if not tokens:
        return False
    words = {stem(t) for t in TOKEN_RE.findall(low)}
    if len(tokens) == 1:
        # One word, and the SOP may have inflected it: a procedure writes
        # "personnel are trained" where the requirement says "training". Only
        # for words long enough for the five-letter stem to mean something;
        # "risk", "form", "may" still have to appear as themselves.
        return len(keyword.strip()) > STEM and tokens[0] in words
    return all(t in words for t in tokens)


def keyword_hits(keyword, sections):
    """Sections and sentences that address the keyword."""
    hits = []
    for s in sections:
        title = s.get("title") or ""
        in_heading = matches(keyword, title)
        best = None
        for sent in sentences(s.get("text") or ""):
            if matches(keyword, sent):
                best = sent
                break
        if not best and not in_heading:
            continue
        hits.append({
            "section": s.get("label") or s.get("heading"),
            "in_heading": in_heading,
            "sentence": (best or title)[:320],
        })
    return hits


def is_strong(keyword):
    """A phrase, or a long word, is specific enough to mean something.

    A single short word ("method", "record", "change") matches almost any
    procedure, so one of those alone must never read as evidence that a
    requirement is addressed.
    """
    return " " in keyword.strip() or len(keyword.strip()) >= 10


def screen_requirement(req, sections, has_any_record_language):
    signals, evidence = [], []
    heading_hit = False
    strong = 0
    for kw in req.get("keywords", []):
        hits = keyword_hits(kw, sections)
        if not hits:
            continue
        signals.append({"keyword": kw, "strong": is_strong(kw),
                        "sections": [h["section"] for h in hits][:4]})
        if is_strong(kw):
            strong += 1
        for h in hits:
            heading_hit = heading_hit or h["in_heading"]
            if not any(e["sentence"] == h["sentence"] for e in evidence):
                evidence.append({"section": h["section"], "sentence": h["sentence"],
                                 "matched": kw})
    distinct = len(signals)
    if strong >= 2 or (strong == 1 and heading_hit):
        screen = "evidence"
    elif strong == 1 or distinct >= 1:
        screen = "weak"
    else:
        screen = "none"
    # Most specific evidence first: the reviewer should see the sentence that
    # matched a whole phrase before one that matched a single word, or the
    # first line of the definitions section becomes the evidence for a
    # requirement about verification.
    evidence.sort(key=lambda e: (not is_strong(e["matched"]), -len(e["matched"])))
    row = {
        "id": req["id"],
        "clause": req["clause"],
        "name": req["name"],
        "intent": req["intent"],
        "ask": req.get("ask"),
        "documented_procedure": bool(req.get("documented_procedure")),
        "records_required": bool(req.get("records_required")),
        "screen": screen,
        "signal_count": distinct,
        "strong_signal_count": strong,
        "signals": signals[:10],
        "evidence": evidence[:3],
        "procedure_gap": bool(req.get("documented_procedure")) and screen == "none",
        "record_gap": bool(req.get("records_required")) and not has_any_record_language,
    }
    return row


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--extract", required=True)
    ap.add_argument("--applicability", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--all-evidence", action="store_true",
                    help="keep every matching sentence, not the first three")
    args = ap.parse_args()

    extract = json.load(open(args.extract))
    applicability = json.load(open(args.applicability))
    sections = extract.get("sections", [])
    if not sections:
        sys.exit("extract.json holds no sections - the SOP could not be read; "
                 "do not screen, report that instead")

    record_language = bool(extract.get("retention_statements")) or bool(
        extract.get("canonical_parts", {}).get("records", {}).get("found")) or bool(
        extract.get("internal_refs"))

    chosen_types = set(applicability.get("classification", {}).get("chosen", []))

    results, missing, set_aside = [], [], []
    for plan in applicability.get("screen_plan", []):
        rset = load_set(plan["set_id"])
        if rset is None:
            missing.append(plan["set_id"])
            continue
        wanted = plan["clauses"]
        for req in rset["requirements"]:
            if wanted != "all" and req["clause"] not in wanted and req["id"] not in wanted:
                continue
            # A requirement scoped to other subjects is set aside, not screened -
            # and listed, so the reviewer can see what was left out and say so if
            # the subject was classified wrongly.
            scoped = req.get("sop_types")
            if scoped and chosen_types and not (chosen_types & set(scoped)):
                set_aside.append({"set_id": rset["set_id"], "id": req["id"],
                                  "clause": req["clause"], "name": req["name"],
                                  "applies_to_subjects": scoped})
                continue
            row = screen_requirement(req, sections, record_language)
            if args.all_evidence:
                row["evidence"] = row["evidence"]
            row["set_id"] = rset["set_id"]
            row["set_title"] = rset["title"]
            row["set_status"] = rset.get("status")
            row["why_applicable"] = plan["why"]
            results.append(row)

    counts = {"evidence": 0, "weak": 0, "none": 0}
    for r in results:
        counts[r["screen"]] += 1

    out = {
        "sop": applicability.get("sop"),
        "classification": applicability.get("classification"),
        "context": applicability.get("context"),
        "screened": len(results),
        "counts": counts,
        "requirements": results,
        "procedure_gaps": [r["id"] for r in results if r["procedure_gap"]],
        "record_language_found": record_language,
        "sets_with_no_requirement_file": sorted(set(missing)),
        "set_aside": set_aside,
        "reminder": "A screen is not a verdict. 'none' is where to look, not a finding; "
                    "'evidence' is a mention, not compliance. Read the section before "
                    "deciding, and say Not checked where you could not.",
    }

    os.makedirs(args.out, exist_ok=True)
    dest = os.path.join(args.out, "coverage.json")
    with open(dest, "w") as fh:
        json.dump(out, fh, indent=2)

    print("wrote %s" % dest)
    print("  screened %d requirements: %d with evidence, %d weak, %d with no keyword match"
          % (len(results), counts["evidence"], counts["weak"], counts["none"]))
    if out["procedure_gaps"]:
        print("  documented-procedure requirements with no match: %s"
              % ", ".join(out["procedure_gaps"]))
    if not record_language:
        print("  NOTE: the SOP names no records, forms or retention anywhere - every "
              "records requirement is a candidate gap")
    by_set = {}
    for r in results:
        by_set.setdefault(r["set_id"], []).append(r)
    for set_id, rows in by_set.items():
        nones = [r["clause"] for r in rows if r["screen"] == "none"]
        print("  %-18s %2d screened, no match: %s"
              % (set_id, len(rows), ", ".join(nones) if nones else "-"))
    if set_aside:
        print("  set aside as belonging to another subject (%d): %s"
              % (len(set_aside), ", ".join(r["clause"] for r in set_aside)))
    if out["sets_with_no_requirement_file"]:
        print("  no requirement file for: %s (use the reference markdown)"
              % ", ".join(out["sets_with_no_requirement_file"]))


if __name__ == "__main__":
    main()
