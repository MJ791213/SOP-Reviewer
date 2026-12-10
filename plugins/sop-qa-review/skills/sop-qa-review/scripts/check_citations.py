#!/usr/bin/env python3
"""Check every standard and regulation the SOP cites.

    python3 check_citations.py --extract <dir>/extract.json --out <dir>
                               [--controlled-list <file.json|.csv|.xlsx>]

Two sources, in this order of authority:

  1. The company's controlled standards list, when there is one: the file
     given with --controlled-list, or assets/controlled-standards-list.json
     once it has entries. What that list says is the answer.
  2. The skill's own register, assets/standards-register.json: a convenience
     aid. A result that rests on it alone always says "confirm", and a row
     marked Unverified is never used to call a citation superseded.

Writes <dir>/citations.json: one row per distinct citation with a result.

  OK                 the edition cited is the edition on the list / register
  EDITION DIFFERS    the list / register gives a different edition
  NO EDITION CITED   cited without a year where the list / register has one
  NOT ON LIST        a controlled list was supplied and does not carry it
  UNVERIFIED         neither source can say: look it up before reporting

and, separately, retired wording (QSR, a retired Part 820 section, IVDD ...),
the same standard cited with two editions, and standards on the controlled
list's "withdrawn / obsolete" rows that the SOP still cites.

A controlled list can be JSON ({"entries": [{"designation": "ISO 13485",
"edition": "2016", "title": "...", "status": "active"}]}) or a CSV / XLSX whose
header row names a standard column and, optionally, edition, title and status
columns. "ISO 13485:2016" in one cell is split into designation and edition.
"""
import argparse
import csv
import json
import os
import re
import sys

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGISTER = os.path.join(SKILL_DIR, "assets", "standards-register.json")
CONTROLLED_DEFAULT = os.path.join(SKILL_DIR, "assets", "controlled-standards-list.json")

STD_RE = re.compile(
    r"\b(?:(?:ANSI|AAMI|EN|BS|DIN|JIS|NF|SS|AS|CSA|UNE)[\s/]+)*"
    r"(ISO/IEC|ISO/TR|ISO/TS|IEC/TR|IEC/TS|ISO|IEC|ASTM|CLSI)"
    r"\s*(TR|TS)?\s*([A-Z]?\d{2,5}(?:[-‑]\d+)*)"
    r"(?:\s*[:\-]\s*((?:19|20)\d{2}))?", re.I)
CFR_RE = re.compile(r"\b(\d{1,2})\s*CFR\s*(?:Parts?\s*)?(\d+)(?:\.(\d+))?", re.I)
EU_RE = re.compile(r"(?:\(EU\)|\(EC\)|EU|EC)?\s*(?:No\.?\s*)?((?:19|20)\d{2}/\d{2,4})|"
                   r"\b(IVDR|MDR|IVDD|MDD|AIMDD)\b")
EU_NAMES = {"2017/746": "IVDR", "2017/745": "MDR", "98/79": "IVDD", "93/42": "MDD",
            "90/385": "AIMDD"}
ADOPTION_RE = re.compile(r"\b(ANSI|AAMI|EN|BS|DIN|JIS|NF)\b")

STANDARD_COL = re.compile(r"standard|designation|document|number|reference|regulation|citation",
                          re.I)
EDITION_COL = re.compile(r"edition|year|version|date|revision|issue", re.I)
TITLE_COL = re.compile(r"title|description|name|subject", re.I)
STATUS_COL = re.compile(r"status|state|active|current|applicab", re.I)
INACTIVE_RE = re.compile(r"withdrawn|obsolete|superseded|inactive|retired|not applicable|"
                         r"replaced|historical", re.I)


def designation_of(text):
    """(designation, edition, adoption) for one citation, or (None, None, None)."""
    t = re.sub(r"\s+", " ", (text or "").replace("‑", "-")).strip()
    m = STD_RE.search(t)
    if m:
        body = m.group(1).upper()
        kind = (m.group(2) or "").upper()
        if kind and "/" not in body:
            body = "%s/%s" % (body, kind)
        ad = ADOPTION_RE.search(t[:m.start(1)] if m.start(1) else "")
        return "%s %s" % (body, m.group(3).upper()), m.group(4), ad.group(1) if ad else None
    m = CFR_RE.search(t)
    if m:
        return "%s CFR %s" % (m.group(1), m.group(2)), None, None
    m = EU_RE.search(t)
    if m:
        if m.group(2):
            return m.group(2).upper(), None, None
        num = m.group(1)
        for key, name in EU_NAMES.items():
            if num.startswith(key):
                return name, None, None
        return "EU %s" % num, None, None
    return None, None, None


def load_register():
    if not os.path.isfile(REGISTER):
        return {"entries": [], "retired_wording": []}
    return json.load(open(REGISTER))


def rows_from_table(rows):
    """Entries from a header row plus data rows (CSV or XLSX)."""
    rows = [[("" if c is None else str(c)).strip() for c in r] for r in rows]
    rows = [r for r in rows if any(r)]
    if not rows:
        return []
    head_i = 0
    for i, r in enumerate(rows[:6]):
        if any(STANDARD_COL.search(c) for c in r) or any(EDITION_COL.search(c) for c in r):
            head_i = i
            break
    head = rows[head_i]

    def col(rx, skip=()):
        for i, c in enumerate(head):
            if i not in skip and c and rx.search(c):
                return i
        return None

    c_std = col(STANDARD_COL)
    if c_std is None:
        c_std = 0
    c_ed = col(EDITION_COL, skip=(c_std,))
    c_title = col(TITLE_COL, skip=(c_std, c_ed))
    c_status = col(STATUS_COL, skip=(c_std, c_ed, c_title))
    out = []
    for r in rows[head_i + 1:]:
        def cell(i, r=r):
            return r[i] if i is not None and i < len(r) else ""
        raw = cell(c_std)
        if not raw:
            continue
        des, ed, _ = designation_of(raw)
        if not des:
            # A list may put the number and the body in separate words; try the row.
            des, ed, _ = designation_of(" ".join(r))
        if not des:
            continue
        ed_cell = cell(c_ed)
        m = re.search(r"((?:19|20)\d{2})", ed_cell)
        out.append({"designation": des, "edition": ed or (m.group(1) if m else None),
                    "edition_text": ed_cell or None, "title": cell(c_title) or None,
                    "status": cell(c_status) or None, "as_listed": raw})
    return out


def load_controlled(path):
    """Entries of a controlled standards list, or [] when there is none."""
    if not path or not os.path.isfile(path):
        return [], None
    ext = os.path.splitext(path)[1].lower()
    if ext == ".json":
        doc = json.load(open(path))
        entries = []
        for e in doc.get("entries") or []:
            des, ed, _ = designation_of(e.get("designation") or e.get("standard") or "")
            if not des:
                continue
            entries.append({"designation": des,
                            "edition": str(e["edition"]) if e.get("edition") else ed,
                            "edition_text": e.get("edition_text"), "title": e.get("title"),
                            "status": e.get("status"), "as_listed": e.get("designation")})
        return entries, doc.get("name") or os.path.basename(path)
    if ext in (".csv", ".tsv", ".txt"):
        with open(path, newline="", encoding="utf-8-sig", errors="replace") as fh:
            sample = fh.read(4096)
            fh.seek(0)
            try:
                dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
            except csv.Error:
                dialect = csv.excel
            return rows_from_table(list(csv.reader(fh, dialect))), os.path.basename(path)
    if ext in (".xlsx", ".xlsm"):
        try:
            import openpyxl
        except ImportError:
            sys.exit("openpyxl is required to read an .xlsx standards list: pip install openpyxl")
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        entries = []
        for ws in wb.worksheets:
            entries.extend(rows_from_table(list(ws.iter_rows(values_only=True))))
        return entries, os.path.basename(path)
    sys.exit("unsupported standards list %r - give a .json, .csv or .xlsx" % ext)


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--extract", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--controlled-list", help="the company's controlled standards list")
    args = ap.parse_args()
    if not os.path.isfile(args.extract):
        sys.exit("not a file: %s" % args.extract)
    extract = json.load(open(args.extract))

    register = load_register()
    reg = {e["designation"].upper(): e for e in register["entries"]}
    controlled, list_name = load_controlled(args.controlled_list or CONTROLLED_DEFAULT)
    if args.controlled_list and not controlled:
        sys.exit("no standards could be read from %s" % args.controlled_list)
    ctl = {}
    for e in controlled:
        ctl.setdefault(e["designation"].upper(), []).append(e)

    # Many standards lists carry standards only. Then a regulation is not
    # "missing from the list": it is outside it, and the register answers.
    reg_like = re.compile(r"\bCFR\b|^IVDR$|^MDR$|^EU ")
    list_has_regulations = any(reg_like.search(k) for k in ctl)

    rows, by_designation = [], {}
    for c in extract.get("citations") or []:
        des, ed, adoption = designation_of(c["citation"])
        if not des:
            continue
        ed = ed or c.get("edition")
        key = (des.upper(), ed)
        row = by_designation.get(key)
        if row:
            if c["section"] not in row["sections"]:
                row["sections"].append(c["section"])
            continue
        row = {"citation": c["citation"], "designation": des, "edition_cited": ed,
               "adoption": adoption, "sections": [c["section"]]}
        by_designation[key] = row
        rows.append(row)

    for row in rows:
        key = row["designation"].upper()
        listed = ctl.get(key) or []
        r = reg.get(key)
        row["list_edition"] = None
        row["register_edition"] = None
        if r:
            row["register_edition"] = r["current"]
            row["register_confidence"] = r["confidence"]
            if r.get("amendments"):
                row["register_amendments"] = r["amendments"]
            if r.get("note"):
                row["register_note"] = r["note"]
        if listed:
            active = [e for e in listed if not INACTIVE_RE.search(e.get("status") or "")]
            use = active or listed
            row["list_edition"] = ", ".join(sorted({e["edition"] for e in use if e["edition"]})) or None
            row["list_status"] = "; ".join(sorted({e["status"] for e in use if e.get("status")})) or None
            row["basis"] = "controlled list"
            editions = {e["edition"] for e in use if e["edition"]}
            if not active:
                row["result"] = "EDITION DIFFERS"
                row["detail"] = ("The controlled list marks %s as %s." %
                                 (row["designation"], row["list_status"] or "not active"))
            elif not row["edition_cited"]:
                row["result"] = "NO EDITION CITED" if editions else "OK"
                row["detail"] = ("The controlled list gives %s." % row["list_edition"]
                                 if editions else "On the controlled list; no edition there either.")
            elif not editions or row["edition_cited"] in editions:
                row["result"] = "OK"
                row["detail"] = "Matches the controlled list."
            else:
                row["result"] = "EDITION DIFFERS"
                row["detail"] = ("Cited as :%s; the controlled list gives %s."
                                 % (row["edition_cited"], row["list_edition"]))
        elif controlled and (list_has_regulations or not reg_like.search(key)):
            row["basis"] = "controlled list"
            row["result"] = "NOT ON LIST"
            row["detail"] = ("%s is not on the controlled standards list%s."
                             % (row["designation"],
                                " (the skill's register gives %s - confirm)" % r["current"]
                                if r and r.get("current") else ""))
        elif r and r["confidence"] != "Unverified":
            row["basis"] = "skill register - confirm against the controlled standards list"
            cur = r["current"]
            if cur is None:
                row["result"], row["detail"] = "OK", r["title"]
            elif not row["edition_cited"]:
                row["result"] = "NO EDITION CITED"
                row["detail"] = "The register gives %s as current." % cur
            elif row["edition_cited"] == cur:
                row["result"], row["detail"] = "OK", "Matches the register."
            else:
                row["result"] = "EDITION DIFFERS"
                row["detail"] = "Cited as :%s; the register gives %s as current." % (
                    row["edition_cited"], cur)
        else:
            row["basis"] = "none"
            row["result"] = "UNVERIFIED"
            row["detail"] = ("Neither the controlled list nor a verified register row covers "
                             "this citation. Look it up before reporting anything about it.")

    # The same standard cited with two editions is an internal conflict.
    editions = {}
    for row in rows:
        if row["edition_cited"]:
            editions.setdefault(row["designation"], {})[row["edition_cited"]] = row["sections"]
    conflicts = [{"designation": d, "editions": [{"edition": e, "sections": s}
                                                 for e, s in sorted(eds.items())]}
                 for d, eds in sorted(editions.items()) if len(eds) > 1]

    # Retired wording needs no lookup.
    wording = []
    for s in extract["sections"]:
        for rule in register.get("retired_wording") or []:
            for m in re.finditer(rule["pattern"], s.get("text") or ""):
                start = max(0, m.start() - 70)
                wording.append({"term": m.group(0), "section": s["label"], "why": rule["why"],
                                "context": re.sub(r"\s+", " ",
                                                  s["text"][start:m.end() + 70]).strip()})

    out = {
        "controlled_list": {"used": bool(controlled), "name": list_name if controlled else None,
                            "entries": len(controlled)},
        "citations": rows,
        "edition_conflicts": conflicts,
        "retired_wording": wording,
        "summary": {},
        "note": ("A result based on the skill register is a prompt to confirm, not a finding. "
                 "Only the controlled standards list settles what the company must cite."),
    }
    for row in rows:
        out["summary"][row["result"]] = out["summary"].get(row["result"], 0) + 1

    os.makedirs(args.out, exist_ok=True)
    dest = os.path.join(args.out, "citations.json")
    json.dump(out, open(dest, "w"), indent=2)
    print("wrote %s" % dest)
    print("  %d citations checked against %s" % (
        len(rows), ("the controlled list '%s' (%d entries)" % (list_name, len(controlled))
                    if controlled else "the skill register only (no controlled list supplied)")))
    for row in rows:
        if row["result"] != "OK":
            print("    %-16s %s - %s" % (row["result"], row["citation"], row["detail"]))
    for c in conflicts:
        print("    TWO EDITIONS     %s: %s" % (c["designation"], ", ".join(
            e["edition"] for e in c["editions"])))
    for w in wording:
        print("    RETIRED WORDING  '%s' in %s" % (w["term"], w["section"]))


if __name__ == "__main__":
    main()
