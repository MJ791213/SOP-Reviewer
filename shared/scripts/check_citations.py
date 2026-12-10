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

A standards log that keeps the issuing body and the number in separate columns
(Line ID | Body | Number | Description | Revision | Category | Notes) is read
as such: "ISO (EN)" + "14971" + "2019; (EN: 2019+A11:2021)" becomes ISO 14971,
edition 2019, amendment A11:2021. A row whose notes or category say legacy,
superseded or withdrawn is not an active row. Guidance documents listed by
title only (number "N/A") are looked for in the SOP by their title.

    python3 check_citations.py --dump-list <log.xlsx> --out <dir>

writes <dir>/controlled-standards-list.json from a log, with the rows that
could not be read listed under "problems".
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
    r"(ISO/IEC/IEEE|ISO/IEC|ISO/TR|ISO/TS|IEC/TR|IEC/TS|ISO|IEC|ASTM)"
    r"\s*(TR|TS)?\s*([A-Z]?\d{2,5}(?:[-‑]\d+)*)"
    r"(?:\s*[:\-]\s*((?:19|20)\d{2}))?", re.I)
#: CLSI documents: EP05-A3, EP05-Ed4, MM09, "EP 17". The suffix is the edition.
CLSI_RE = re.compile(r"\b(?:CLSI\s*)?(EP|GP|MM|AUTO|POCT|QMS)\s?(\d{1,3})"
                     r"(?:-?\s?(A\d?|Ed\s?\d))?\b")
ICH_RE = re.compile(r"\bICH\s*([A-Z])\s?(\d+[A-Z]?)", re.I)
MEDDEV_RE = re.compile(r"\bMEDDEV\s*(\d+\.\d+(?:/\d+)?)", re.I)
MDCG_RE = re.compile(r"\bMDCG\s*((?:19|20)\d{2}-\d+(?:-\d+)?)", re.I)
GHTF_RE = re.compile(r"\bSG\s?(\d)\s*[/\s(\-]*N\s?(\d+(?:-\d+)?)", re.I)
IMDRF_RE = re.compile(r"\b(?:IMDRF|GHTF)\b[^.;\n]{0,40}?\bN\s?(\d{1,3})(?!\d)", re.I)
EN_ONLY_RE = re.compile(r"\bEN\s+(\d{3,5}(?:[-‑]\d+)*)(?:\s*[:\-]\s*((?:19|20)\d{2}))?")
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
                         r"replaced|historical|legacy|lagacy|cancell?ed|not active", re.I)
BODY_COL = re.compile(r"^\s*(?:governing\s+|issuing\s+)?(?:body|organi[sz]ation|issuer|"
                      r"publisher|source)\s*$", re.I)
NUMBER_COL = re.compile(r"^\s*(?:standard\s+|document\s+)?(?:number|no\.?|#|designation)\s*$",
                        re.I)
#: A row is legacy when the log says so at the start of a note or a category.
LEGACY_RE = re.compile(r"\b(?:legacy|lagacy)\b|\bwithdrawn\b|\bcancell?ed\b|"
                       r"\bnot active\b|\bsuperseded by\b", re.I)
ORDINAL_RE = re.compile(r"\b(\d+)(?:st|nd|rd|th)\s+ed", re.I)


def ordinal_of(suffix):
    """Edition number of a CLSI suffix: A -> 1, A3 -> 3, Ed4 -> 4."""
    if not suffix:
        return None
    m = re.search(r"\d+", suffix)
    return int(m.group(0)) if m else 1


def editions_in(text):
    """(editions, amendments, ordinal) from a free-text revision cell.

    "2019; (EN: 2019+A11:2021)" -> (["2019"], ["A11:2021"], None)
    "2015(R2021)+AMD1:2020"     -> (["2015"], ["AMD1:2020"], None)
    "4th ed. 2025"              -> (["2025"], [], 4)
    """
    t = re.sub(r"\s+", " ", str(text or ""))
    amendments = [re.sub(r"\s+", "", a) for a in re.findall(
        r"\b(?:Amd|AMD|A|AC)\s?\d+\s?:\s?(?:19|20)\d{2}", t)]
    bare = re.sub(r"\b(?:Amd|AMD|A|AC)\s?\d+\s?:\s?(?:19|20)\d{2}", " ", t)
    bare = re.sub(r"\(?\bR\s?(?:19|20)\d{2}\)?", " ", bare)       # reaffirmed
    years = []
    for y in re.findall(r"(?<!\d)((?:19|20)\d{2})(?!\d)", bare):
        if y not in years:
            years.append(y)
    m = ORDINAL_RE.search(t) or re.search(r"\bEdition\s+(\d+)", t, re.I)
    return years, amendments, (int(m.group(1)) if m else None)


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
        number, edition = m.group(3).upper(), m.group(4)
        if body == "ASTM":
            y = re.fullmatch(r"([A-Z]?\d+)-(\d{2})", number)
            if y:
                number = y.group(1)
                edition = edition or ("20" if int(y.group(2)) < 60 else "19") + y.group(2)
        return "%s %s" % (body, number), edition, ad.group(1) if ad else None
    m = CFR_RE.search(t)
    if m:
        return "%s CFR %s" % (m.group(1), m.group(2)), None, None
    m = CLSI_RE.search(t)
    if m:
        return "CLSI %s%02d" % (m.group(1).upper(), int(m.group(2))), None, None
    m = ICH_RE.search(t)
    if m:
        return "ICH %s%s" % (m.group(1).upper(), m.group(2).upper()), None, None
    m = MEDDEV_RE.search(t)
    if m:
        return "MEDDEV %s" % m.group(1), None, None
    m = MDCG_RE.search(t)
    if m:
        return "MDCG %s" % m.group(1), None, None
    if re.search(r"\b(?:IMDRF|GHTF)\b", t, re.I):
        m = GHTF_RE.search(t)
        if m:
            return "GHTF SG%s/N%s" % (m.group(1), m.group(2)), None, None
        m = IMDRF_RE.search(t)
        if m:
            return "IMDRF N%s" % m.group(1), None, None
    m = EN_ONLY_RE.search(t)
    if m:
        return "EN %s" % m.group(1), m.group(2), "EN"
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


def clsi_ordinal(text):
    m = CLSI_RE.search(text or "")
    return ordinal_of(m.group(3)) if m and m.group(3) else None


def rows_from_log(rows, head_i, c_body, c_num, problems):
    """Entries of a log that keeps the issuing body and the number apart."""
    head = rows[head_i]

    def col(rx, skip=()):
        for i, c in enumerate(head):
            if i not in skip and c and rx.search(c):
                return i
        return None

    c_line = col(re.compile(r"^\s*(?:line|item|index)?\s*(?:id|no\.?|#)\s*$", re.I),
                 skip=(c_body, c_num))
    c_ed = col(EDITION_COL, skip=(c_body, c_num, c_line))
    c_title = col(TITLE_COL, skip=(c_body, c_num, c_line, c_ed))
    c_cat = col(re.compile(r"categor|type|area", re.I), skip=(c_body, c_num, c_line))
    c_notes = col(re.compile(r"note|comment|remark|status", re.I), skip=(c_body, c_num))
    out = []
    for r in rows[head_i + 1:]:
        def cell(i, r=r):
            return r[i] if i is not None and i < len(r) else ""
        body_raw, number, title = cell(c_body), cell(c_num), cell(c_title)
        if not (body_raw or number or title):
            continue
        line = cell(c_line) or None
        where = "line %s" % line if line else "a row"
        # "ISO (EN)" -> ISO; "ANSI / AAMI / IEC" -> ANSI/AAMI/IEC; "ISO/ EN ISO" -> EN ISO.
        body = re.sub(r"\([^)]*\)", " ", body_raw)
        body = re.sub(r"\s*/\s*", "/", body)
        body = re.sub(r"\s+", " ", body).strip()
        body = re.sub(r"^ISO/EN ISO$", "EN ISO", body)
        num = re.sub(r"^([A-Za-z]{1,4})\s+(\d)", r"\1\2", number.strip())
        as_listed = re.sub(r"\s+", " ", ("%s %s" % (body_raw, number)).strip())
        years, amendments, ordinal = editions_in(cell(c_ed))
        legacy = bool(LEGACY_RE.search(cell(c_notes)) or LEGACY_RE.search(cell(c_cat)))
        entry = {"line": line, "as_listed": as_listed, "title": title or None,
                 "edition": years[0] if years else None, "editions": years,
                 "amendments": amendments, "edition_ordinal": ordinal,
                 "edition_text": cell(c_ed) or None,
                 "status": "legacy" if legacy else "active",
                 "category": cell(c_cat) or None, "notes": cell(c_notes) or None}
        if re.search(r"\d", body) or not body:
            problems.append("%s: the body column holds %r, not an issuing body - the row "
                            "could not be used" % (where, body_raw))
            continue
        seen_a = []
        entry["amendments"] = [a for a in amendments if not (a in seen_a or seen_a.append(a))]
        if (not num or num.upper() in ("N/A", "NA", "-", "NONE")
                or (re.search(r"guidance", body, re.I) and not designation_of(num)[0])):
            # A guidance document known by its title only.
            entry["designation"] = None
            entry["kind"] = "guidance"
            if not title:
                problems.append("%s: no number and no title" % where)
                continue
            out.append(entry)
            continue
        des, ed, _ = designation_of(num)
        if not des:
            des, ed, _ = designation_of("%s %s" % (body, num))
        if des and des.startswith(("21 CFR", "IVDR", "MDR", "IVDD", "MDD", "EU ")):
            # A regulation has no edition: the current text is the one in force.
            entry["edition"], entry["editions"] = None, []
        elif ed and ed not in entry["editions"]:
            entry["editions"].insert(0, ed)
            entry["edition"] = entry["edition"] or ed
        entry["designation"] = des or re.sub(r"\s+", " ", "%s %s" % (body, num)).upper()
        entry["kind"] = "standard" if des else "other"
        # "ISO (EN) 13612" is found whether the SOP writes ISO 13612 or EN 13612.
        if des and des.startswith("ISO ") and re.search(r"\bEN\b", body_raw):
            entry["aliases"] = ["EN " + des[4:]]
        out.append(entry)
    return out


def rows_from_table(rows, problems=None):
    """Entries from a header row plus data rows (CSV or XLSX)."""
    problems = problems if problems is not None else []
    rows = [[("" if c is None else str(c)).strip() for c in r] for r in rows]
    rows = [r for r in rows if any(r)]
    if not rows:
        return []
    head_i = 0
    for i, r in enumerate(rows[:6]):
        body_cols = [j for j, c in enumerate(r) if BODY_COL.search(c)]
        num_cols = [j for j, c in enumerate(r) if NUMBER_COL.search(c)]
        if body_cols and num_cols:
            return rows_from_log(rows, i, body_cols[0], num_cols[0], problems)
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


def load_controlled(path, problems=None):
    """Entries of a controlled standards list, or [] when there is none."""
    problems = problems if problems is not None else []
    if not path or not os.path.isfile(path):
        return [], None
    ext = os.path.splitext(path)[1].lower()
    if ext == ".json":
        doc = json.load(open(path))
        entries = []
        for e in doc.get("entries") or []:
            raw = e.get("designation") or e.get("standard") or ""
            des, ed, _ = designation_of(raw)
            if not des and e.get("kind") != "guidance":
                des = re.sub(r"\s+", " ", raw).strip().upper() or None
            if not des and not e.get("title"):
                continue
            edition = str(e["edition"]) if e.get("edition") else ed
            entries.append({"designation": des, "edition": edition,
                            "editions": [str(x) for x in e.get("editions") or []]
                            or ([edition] if edition else []),
                            "amendments": e.get("amendments") or [],
                            "edition_ordinal": e.get("edition_ordinal"),
                            "edition_text": e.get("edition_text"), "title": e.get("title"),
                            "status": e.get("status"), "kind": e.get("kind"),
                            "line": e.get("line"), "notes": e.get("notes"),
                            "aliases": e.get("aliases") or [],
                            "as_listed": e.get("as_listed") or raw})
        name = doc.get("name") or os.path.basename(path)
        if doc.get("source_document"):
            name = "%s (%s%s)" % (name, doc["source_document"],
                                  ", Rev %s" % doc["source_revision"]
                                  if doc.get("source_revision") else "")
        return entries, name
    if ext in (".csv", ".tsv", ".txt"):
        with open(path, newline="", encoding="utf-8-sig", errors="replace") as fh:
            sample = fh.read(4096)
            fh.seek(0)
            try:
                dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
            except csv.Error:
                dialect = csv.excel
            return (rows_from_table(list(csv.reader(fh, dialect)), problems),
                    os.path.basename(path))
    if ext in (".xlsx", ".xlsm"):
        try:
            import openpyxl
        except ImportError:
            sys.exit("openpyxl is required to read an .xlsx standards list: pip install openpyxl")
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        entries = []
        for ws in wb.worksheets:
            rows = list(ws.iter_rows(values_only=True))
            # A cover sheet with its own revision history is not the list.
            if any(c is not None and BODY_COL.search(str(c)) for r in rows[:6] for c in r) \
                    or len(wb.worksheets) == 1:
                entries.extend(rows_from_table(rows, problems))
        if not entries:
            for ws in wb.worksheets:
                entries.extend(rows_from_table(list(ws.iter_rows(values_only=True)), problems))
        return entries, os.path.basename(path)
    sys.exit("unsupported standards list %r - give a .json, .csv or .xlsx" % ext)


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--extract")
    ap.add_argument("--out", required=True)
    ap.add_argument("--controlled-list", help="the company's controlled standards list")
    ap.add_argument("--no-controlled-list", action="store_true",
                    help="ignore the built-in controlled list: the skill register answers")
    ap.add_argument("--dump-list", metavar="LOG",
                    help="read a standards log (.xlsx / .csv) and write it to "
                         "<out>/controlled-standards-list.json; no SOP is checked")
    ap.add_argument("--source-document", help="with --dump-list: the log's document id and title")
    ap.add_argument("--source-revision", help="with --dump-list: the log's revision")
    ap.add_argument("--source-date", help="with --dump-list: the log's publication date")
    args = ap.parse_args()
    if args.dump_list:
        problems = []
        entries, _ = load_controlled(args.dump_list, problems)
        if not entries:
            sys.exit("no standards could be read from %s" % args.dump_list)
        os.makedirs(args.out, exist_ok=True)
        dest = os.path.join(args.out, "controlled-standards-list.json")
        json.dump({"schema": "controlled-standards-list/2",
                   "name": "Controlled standards list", "status": "PROVIDED",
                   "source_document": args.source_document,
                   "source_revision": args.source_revision,
                   "source_date": args.source_date,
                   "entries": entries, "problems": problems},
                  open(dest, "w"), indent=1, ensure_ascii=False)
        print("wrote %s: %d entries (%d legacy, %d by title only), %d problem(s)" % (
            dest, len(entries), sum(1 for e in entries if e.get("status") == "legacy"),
            sum(1 for e in entries if not e.get("designation")), len(problems)))
        for pr in problems:
            print("    PROBLEM  %s" % pr)
        return
    if not args.extract or not os.path.isfile(args.extract):
        sys.exit("not a file: %s" % args.extract)
    extract = json.load(open(args.extract))

    register = load_register()
    reg = {e["designation"].upper(): e for e in register["entries"]}
    list_problems = []
    controlled, list_name = ([], None) if args.no_controlled_list else load_controlled(
        args.controlled_list or CONTROLLED_DEFAULT, list_problems)
    if args.controlled_list and not controlled:
        sys.exit("no standards could be read from %s" % args.controlled_list)
    ctl = {}
    for e in controlled:
        if e.get("designation"):
            ctl.setdefault(e["designation"].upper(), []).append(e)
            for alias in e.get("aliases") or []:
                if alias.upper() != e["designation"].upper():
                    ctl.setdefault(alias.upper(), []).append(e)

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
        if des.startswith("CLSI "):
            row["edition_ordinal_cited"] = clsi_ordinal(c["citation"])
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
            editions = set()
            for e in use:
                editions |= set(e.get("editions") or ([e["edition"]] if e["edition"] else []))
            row["list_edition"] = ", ".join(sorted(editions)) or None
            row["list_edition_text"] = "; ".join(
                e["edition_text"] for e in use if e.get("edition_text")) or None
            row["list_status"] = "; ".join(sorted({e["status"] for e in use if e.get("status")})) or None
            row["list_lines"] = [e["line"] for e in use if e.get("line")] or None
            row["basis"] = "controlled list"
            ordinals = {e["edition_ordinal"] for e in use if e.get("edition_ordinal")}
            cited_ord = row.get("edition_ordinal_cited")
            if active and cited_ord and ordinals and cited_ord not in ordinals:
                row["result"] = "EDITION DIFFERS"
                row["detail"] = ("Cited as edition %d (%s); the controlled list gives %s."
                                 % (cited_ord, row["citation"], row["list_edition_text"]))
            elif active and cited_ord and ordinals:
                row["result"] = "OK"
                row["detail"] = "Matches the controlled list (%s)." % row["list_edition_text"]
            elif not active:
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
        elif controlled and re.sub(r"-\d+$", "", key) != key and ctl.get(
                re.sub(r"(-\d+)+$", "", key)):
            parent = ctl[re.sub(r"(-\d+)+$", "", key)][0]
            row["basis"] = "controlled list"
            row["result"] = "UNVERIFIED"
            row["detail"] = ("The controlled list carries %s (%s) without the part number, "
                             "so it cannot settle %s.%s" % (
                                 parent["designation"], parent.get("edition_text") or "no edition",
                                 row["designation"],
                                 " List note: %s" % parent["notes"] if parent.get("notes") else ""))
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

    # Guidance the list knows by title only: found in the SOP by that title.
    def squash(t):
        return re.sub(r"[^a-z0-9]", "", (t or "").lower())

    titles_cited = []
    for e in controlled:
        title = re.split(r"[;(]", e.get("title") or "")[0]
        key = squash(title)
        if e.get("designation") or len(key) < 24:
            continue
        hits = [s["label"] for s in extract["sections"] if key in squash(s.get("text"))]
        if hits:
            titles_cited.append({
                "title": e["title"], "sections": hits, "list_edition": e.get("edition_text"),
                "list_status": e.get("status"), "line": e.get("line"),
                "result": "OK" if e.get("status") != "legacy" else "LEGACY ON LIST",
                "detail": ("On the controlled list (%s). Check the year the SOP gives "
                           "against it." % (e.get("edition_text") or "no date")
                           if e.get("status") != "legacy" else
                           "The controlled list marks this guidance as legacy: %s"
                           % (e.get("notes") or "no longer current"))})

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
                            "entries": len(controlled), "problems": list_problems},
        "citations": rows,
        "guidance_cited_by_title": titles_cited,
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
    for t in titles_cited:
        if t["result"] != "OK":
            print("    %-16s %s" % (t["result"], t["title"][:80]))
    for pr in list_problems:
        print("    LIST PROBLEM     %s" % pr)
    for c in conflicts:
        print("    TWO EDITIONS     %s: %s" % (c["designation"], ", ".join(
            e["edition"] for e in c["editions"])))
    for w in wording:
        print("    RETIRED WORDING  '%s' in %s" % (w["term"], w["section"]))


if __name__ == "__main__":
    main()
