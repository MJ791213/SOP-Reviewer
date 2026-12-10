#!/usr/bin/env python3
"""Compare two revisions of an SOP and test the revision history against the result.

    python3 diff_revisions.py --old <old>/extract.json --new <new>/extract.json --out <dir>

Run extract_sop.py on each revision first, into separate directories.

Writes <dir>/diff.json:

  changes          every difference in the body, section by section: sections
                   added, removed or renumbered; sentences added, removed or
                   reworded; and for a reworded sentence the numbers that moved
                   ("90 days" -> "60 days")
  claims           each claim of the new revision's latest revision history
                   entry, with the differences that support it
  done_not_claimed substantive differences that no claim mentions
  claimed_not_done claims with no difference behind them

"Substantive" means the difference touches a requirement word (shall, must),
a number, a role, a record or a referenced document. Formatting, pagination,
the header and the revision history table itself are never reported as
changes needing an entry.

The matching of a difference to a claim is a keyword match: a suggestion. The
reviewer reads both lists and decides. A reworded sentence whose meaning did
not change needs no entry; a changed limit, interval, responsibility or record
always does.
"""
import argparse
import difflib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from docx_common import normalise, revision_sort_key  # noqa: E402

HISTORY_RE = re.compile(r"revision history|change history|document history|version history", re.I)
SENT_SPLIT_RE = re.compile(r"(?<=[.;!?])\s+(?=[A-Z0-9(])|\n+")
NUMBER_RE = re.compile(
    r"\d+(?:\.\d+)?(?:\s*(?:-|–|to)\s*\d+(?:\.\d+)?)?\s*"
    r"(?:(?:calendar|working|business|work)[\s\-]+)?"
    r"(?:%|percent|°\s?[CF]|minutes?|hours?|days?|weeks?|months?|years?|"
    r"mL|µL|uL|mg|ng|µg|g|kg|mm|cm|rpm|cycles?|copies|x)?", re.I)
SUBSTANTIVE_RE = re.compile(
    r"\b(shall|must|required|require[sd]?|not permitted|prohibited|approv\w+|responsib\w+|"
    r"record\w*|retain\w*|retention|verif\w+|validat\w+|accept\w+ criteri\w+|limit\w*|"
    r"within|at least|no more than|minimum|maximum|before|prior to|annual\w*|quarterly|"
    r"monthly|weekly|daily|manager|director|engineer|specialist|officer|supervisor|"
    r"representative|committee|department|assurance|affairs|not)\b|\d", re.I)
STOP = set("the a an and or of to in for on by with is are be as at from that this it its "
           "shall must will may should section sections updated update added add removed "
           "remove revised revise changed change new".split())
CITED_SECTION_RE = re.compile(r"(?:\bsections?|§|\bsec\.|\bclause)\s*(\d+(?:\.\d+)*)", re.I)


def sentences(text):
    return [normalise(s) for s in SENT_SPLIT_RE.split(text or "") if normalise(s)]


def squash(s):
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def words(text):
    return {w[:6] for w in re.findall(r"[a-z][a-z0-9]{2,}", (text or "").lower()) if w not in STOP}


def label(s):
    return s.get("label") or s.get("heading") or "(unnamed)"


def body_sections(extract):
    out = []
    for s in extract["sections"]:
        title = s.get("title") or s.get("heading") or ""
        if HISTORY_RE.search(title):
            continue
        if not (s.get("text") or "").strip() and not s.get("number"):
            continue
        out.append(s)
    return out


def match_sections(old, new):
    """Pair sections: same number and title, then same title, then similar text."""
    pairs, used_old, used_new = [], set(), set()

    def key_title(s):
        return squash(s.get("title") or s.get("heading"))

    for by in ("number+title", "title", "text"):
        for j, n in enumerate(new):
            if j in used_new:
                continue
            best, best_score = None, 0.0
            for i, o in enumerate(old):
                if i in used_old:
                    continue
                if by == "number+title":
                    ok = o.get("number") == n.get("number") and key_title(o) == key_title(n)
                    score = 1.0 if ok else 0.0
                elif by == "title":
                    ok = key_title(o) and key_title(o) == key_title(n)
                    score = 1.0 if ok else 0.0
                else:
                    if not (o.get("text") and n.get("text")):
                        continue
                    score = difflib.SequenceMatcher(None, o["text"][:4000], n["text"][:4000]).ratio()
                    ok = score >= 0.6
                if ok and score > best_score:
                    best, best_score = i, score
            if best is not None:
                used_old.add(best)
                used_new.add(j)
                pairs.append((best, j, by))
    removed = [i for i in range(len(old)) if i not in used_old]
    added = [j for j in range(len(new)) if j not in used_new]
    return pairs, removed, added


def numeric_deltas(a, b):
    na = [normalise(m.group(0)) for m in NUMBER_RE.finditer(a) if m.group(0).strip()]
    nb = [normalise(m.group(0)) for m in NUMBER_RE.finditer(b) if m.group(0).strip()]
    if na == nb:
        return []
    gone = [x for x in na if x not in nb]
    came = [x for x in nb if x not in na]
    out = []
    for i in range(max(len(gone), len(came))):
        out.append({"old": gone[i] if i < len(gone) else None,
                    "new": came[i] if i < len(came) else None})
    return out


def diff_text(old_text, new_text):
    """Sentence-level differences, pairing a removed sentence with its rewording."""
    a, b = sentences(old_text), sentences(new_text)
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    removed, added = [], []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag in ("delete", "replace"):
            removed.extend(a[i1:i2])
        if tag in ("insert", "replace"):
            added.extend(b[j1:j2])
    changes = []
    used = set()
    for r in removed:
        best, best_score = None, 0.0
        for k, ad in enumerate(added):
            if k in used:
                continue
            score = difflib.SequenceMatcher(None, r, ad).ratio()
            if score > best_score:
                best, best_score = k, score
        if best is not None and best_score >= 0.55:
            used.add(best)
            changes.append({"kind": "reworded", "old": r, "new": added[best],
                            "numeric_deltas": numeric_deltas(r, added[best])})
        else:
            changes.append({"kind": "removed_text", "old": r, "new": None, "numeric_deltas": []})
    for k, ad in enumerate(added):
        if k not in used:
            changes.append({"kind": "added_text", "old": None, "new": ad, "numeric_deltas": []})
    return changes


def substantive(change):
    if change["kind"] in ("added_section", "removed_section"):
        return True
    if change.get("numeric_deltas"):
        return True
    if change["kind"] == "reworded":
        # Only what differs between the two wordings counts.
        a, b = set(change["old"].lower().split()), set(change["new"].lower().split())
        return bool(SUBSTANTIVE_RE.search(" ".join(sorted(a ^ b))))
    if change["kind"] == "renumbered":
        return False
    text = change.get("new") or change.get("old") or ""
    return bool(SUBSTANTIVE_RE.search(text))


def claim_matches(claim, change):
    """Does this claim plausibly describe this change? A keyword suggestion."""
    cited = {c.rstrip(".") for c in claim.get("sections_cited") or []}
    nums = {str(change.get(k) or "").rstrip(".") for k in ("number_new", "number_old")}
    nums |= {n[:-2] for n in nums if n.endswith(".0")}
    section_hit = False
    for c in cited:
        c0 = c[:-2] if c.endswith(".0") else c
        for n in nums:
            if n and (n == c or n == c0 or n.startswith(c0 + ".")):
                section_hit = True
    cw = words(claim["claim"])
    tw = words(" ".join(filter(None, [change.get("title"), change.get("old"), change.get("new")])))
    title_w = words(change.get("title") or "")
    shared = cw & tw
    if section_hit:
        return True, "cites the section"
    if title_w and len(title_w & cw) >= max(1, min(2, len(title_w))):
        return True, "names the section title"
    if len(shared) >= 3:
        return True, "shares the words %s" % ", ".join(sorted(shared)[:5])
    return False, None


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--old", required=True, help="extract.json of the previous revision")
    ap.add_argument("--new", required=True, help="extract.json of the revision under review")
    ap.add_argument("--out", required=True)
    ap.add_argument("--force", action="store_true",
                    help="compare even if the revisions look swapped or identical")
    args = ap.parse_args()

    for p in (args.old, args.new):
        if not os.path.isfile(p):
            sys.exit("not a file: %s" % p)
    old, new = json.load(open(args.old)), json.load(open(args.new))

    def rev(ex):
        dc = ex.get("document_control") or {}
        rh = dc.get("revision_history") or {}
        latest = (rh.get("latest") or {}).get("rev")
        return dc.get("header_revision") or ex["document"].get("revision") or latest

    r_old, r_new = rev(old), rev(new)
    warnings = []
    if r_old and r_new:
        k_old, k_new = revision_sort_key(r_old), revision_sort_key(r_new)
        if k_old > k_new and not args.force:
            sys.exit("the files look swapped: --old is Rev %s, --new is Rev %s. Swap them, "
                     "or pass --force." % (r_old, r_new))
        if k_old == k_new:
            warnings.append("Both files read as Rev %s. Either the revision was not raised, or "
                            "one header is wrong. Report it." % r_new)
    else:
        warnings.append("The revision of one file could not be read (old: %s, new: %s); the "
                        "files were compared in the order given." % (r_old, r_new))
    ids_old = {d["id"] for d in old["document"].get("doc_ids") or []}
    ids_new = {d["id"] for d in new["document"].get("doc_ids") or []}
    if ids_old and ids_new and not ids_old & ids_new:
        warnings.append("The two files carry different document ids (%s / %s). Check they are "
                        "revisions of the same document."
                        % (", ".join(sorted(ids_old)), ", ".join(sorted(ids_new))))

    so, sn = body_sections(old), body_sections(new)
    pairs, removed, added = match_sections(so, sn)

    changes = []
    for i in removed:
        changes.append({"kind": "removed_section", "section_old": label(so[i]), "section_new": None,
                        "number_old": so[i].get("number"), "title": so[i].get("title"),
                        "old": (so[i].get("text") or "")[:400], "new": None, "numeric_deltas": []})
    for j in added:
        changes.append({"kind": "added_section", "section_old": None, "section_new": label(sn[j]),
                        "number_new": sn[j].get("number"), "title": sn[j].get("title"),
                        "old": None, "new": (sn[j].get("text") or "")[:400], "numeric_deltas": []})
    for i, j, how in sorted(pairs, key=lambda p: p[1]):
        o, n = so[i], sn[j]
        base = {"section_old": label(o), "section_new": label(n),
                "number_old": o.get("number"), "number_new": n.get("number"),
                "title": n.get("title")}
        if o.get("number") != n.get("number"):
            changes.append(dict(base, kind="renumbered", old=o.get("number"), new=n.get("number"),
                                numeric_deltas=[]))
        if squash(o.get("title")) != squash(n.get("title")):
            changes.append(dict(base, kind="reworded", old="Heading: %s" % o.get("title"),
                                new="Heading: %s" % n.get("title"), numeric_deltas=[]))
        for c in diff_text(o.get("text"), n.get("text")):
            changes.append(dict(base, **c))
    for c in changes:
        c["substantive"] = substantive(c)

    # The revision history, as the new revision tells it.
    dc = new.get("document_control") or {}
    claims = [dict(c) for c in dc.get("latest_entry_claims") or []]
    latest = (dc.get("revision_history") or {}).get("latest") or {}
    for c in claims:
        c["supported_by"] = []
    for idx, ch in enumerate(changes):
        ch["claimed_by"] = []
        for k, c in enumerate(claims):
            hit, why = claim_matches(c, ch)
            if hit:
                ch["claimed_by"].append(k)
                c["supported_by"].append({"change": idx, "why": why})

    admin_only = bool(re.search(r"administrative|editorial|typo|formatting|no change to content|"
                                r"clerical", latest.get("description") or "", re.I))
    done_not_claimed = [dict(ch, index=i) for i, ch in enumerate(changes)
                        if ch["substantive"] and not ch["claimed_by"]]
    claimed_not_done = [c for c in claims if not c["supported_by"]
                        and not re.search(r"initial release|new document", c["claim"], re.I)]

    out = {
        "old": {"file": old.get("file"), "revision": r_old},
        "new": {"file": new.get("file"), "revision": r_new},
        "latest_entry": latest,
        "administrative_only_claimed": admin_only,
        "changes": changes,
        "claims": claims,
        "done_not_claimed": done_not_claimed,
        "claimed_not_done": claimed_not_done,
        "summary": {
            "changes": len(changes),
            "substantive": sum(1 for c in changes if c["substantive"]),
            "sections_added": len(added), "sections_removed": len(removed),
            "numeric_changes": sum(1 for c in changes if c["numeric_deltas"]),
            "done_not_claimed": len(done_not_claimed),
            "claimed_not_done": len(claimed_not_done),
        },
        "warnings": warnings,
        "note": ("The claim matching is a keyword suggestion. Read done_not_claimed and "
                 "claimed_not_done before reporting either: a reworded sentence with the same "
                 "meaning needs no entry; a changed limit, interval, role or record always does."),
    }
    if admin_only and out["summary"]["substantive"]:
        out["warnings"].append(
            "The latest entry describes the revision as administrative or editorial, but %d "
            "substantive difference(s) were found. If any is real, the revision history "
            "misrepresents the revision." % out["summary"]["substantive"])

    os.makedirs(args.out, exist_ok=True)
    dest = os.path.join(args.out, "diff.json")
    json.dump(out, open(dest, "w"), indent=2)
    s = out["summary"]
    print("wrote %s" % dest)
    print("  Rev %s -> Rev %s: %d differences, %d substantive, %d with changed numbers"
          % (r_old or "?", r_new or "?", s["changes"], s["substantive"], s["numeric_changes"]))
    print("  done but not claimed: %d   claimed but not done: %d"
          % (s["done_not_claimed"], s["claimed_not_done"]))
    for c in done_not_claimed[:8]:
        print("    not claimed: [%s] %s" % (c.get("section_new") or c.get("section_old"),
                                            (c.get("new") or c.get("old") or "")[:90]))
    for c in claimed_not_done[:8]:
        print("    not done:    %s" % c["claim"][:100])
    for w in out["warnings"]:
        print("  WARNING: %s" % w)


if __name__ == "__main__":
    main()
