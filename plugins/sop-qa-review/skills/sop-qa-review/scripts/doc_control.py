#!/usr/bin/env python3
"""Document-control checks: file name, page header, page footer, revision history.

Called by extract_sop.py; the result is written to extract.json under
"document_control". Every check is mechanical and returns one of:

    PASS    verified, with the evidence quoted
    FAIL    a defect, with the evidence quoted
    REVIEW  could not be decided from the file (unreadable, absent from this
            format, template-dependent) - say which, never report it as passed
    N/A     does not apply (for example, no change-order column exists)

Judgement stays with the reviewer: in particular, whether each change the
revision history claims is actually present in the body is listed here as
claims to verify, not decided.

ISO 13485:2016 4.2.4 is the requirement behind most of these: documents are
identified, approved before issue, and their current revision status and the
changes to them are identified. QMSR 21 CFR 820.10 incorporates it for the US.
"""
import datetime
import json
import os
import re

from docx_common import (DOC_ID_RE, REV_RE, document_ids, major_revision, normalise,
                         revision_sort_key)

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
#: The company's own document conventions: template id and revision, what the
#: header and footer must carry, where the effective date lives.
CONVENTIONS = os.path.join(SKILL_DIR, "assets", "pillar-conventions.json")


def load_conventions(path=None):
    """The conventions file as a dict, or None when there is none."""
    path = path or CONVENTIONS
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


# --------------------------------------------------------------------------
# Patterns
# --------------------------------------------------------------------------

REV_COL = re.compile(r"\b(rev(ision)?|version|issue|ver)\b\.?", re.I)
DATE_COL = re.compile(r"\b(date|effective|issued|released|approved on)\b", re.I)
AUTHOR_COL = re.compile(
    r"\b(author|by|owner|prepared|originator|revised by|name|initials|approv\w*)\b", re.I)
DESC_COL = re.compile(
    r"\b(description|change|summary|reason|details?|nature|modification|revision history)\b",
    re.I)
DCR_COL = re.compile(r"\b(dcr|change order|change request|co|eco|ecn|ecr|cr|ref(erence)?)\b",
                     re.I)

#: Statements that tell a reader whether a copy is controlled.
CONTROLLED_RE = re.compile(
    r"uncontrolled|controlled (?:copy|document)|printed copies|"
    r"(?:valid|current) only (?:on|in|at)|verify (?:the )?(?:current|latest) "
    r"(?:revision|version)|electronic (?:version|copy) (?:is|in) the "
    r"(?:official|controlled|master)|for reference only when printed|"
    r"official (?:version|copy) (?:is|resides)", re.I)

#: The template or form the document was written on: "FRM-0012 Rev 4",
#: "Template: QT-001", "TMP-0003".
TEMPLATE_RE = re.compile(
    r"\b(?:template|form)\s*(?:id|no\.?|number|#)?\s*[:\-]?\s*([A-Z]{1,6}-?\d{2,6}"
    r"(?:\s*(?:rev(?:ision)?\.?|ver(?:sion)?\.?|r)\s*[:\-]?\s*[0-9A-Z.]+)?)"
    r"|\b((?:FRM|FORM|TMP|TPL|TEMP|QF|QT|F)-\d{2,6}(?:\s*(?:rev\.?|r)\s*[0-9A-Z.]+)?)\b",
    re.I)

TYPED_PAGE_RE = re.compile(r"\bPage\s*\d+\s*(?:of|/)\s*\d+\b", re.I)
PAGE_PATTERN_RE = re.compile(r"\bPage\s*(?:\d+|#)?\s*(?:of|/)\s*(?:\d+|#)?", re.I)

EFFECTIVE_RE = re.compile(
    r"(?:effective|issue[d]?|release[d]?)\s*(?:date)?\s*[:\-]?\s*"
    r"([0-3]?\d[-/\s.](?:[0-1]?\d|[A-Za-z]{3,9})[-/\s.](?:19|20)\d{2}"
    r"|(?:19|20)\d{2}[-/.][0-1]?\d[-/.][0-3]?\d"
    r"|[A-Za-z]{3,9}\.?\s+[0-3]?\d,?\s+(?:19|20)\d{2})", re.I)

DRAFT_RE = re.compile(
    r"\b(draft|tbd|tbc|pending|xx+|to be (?:confirmed|determined|assigned)|n/?a)\b|\?\?+",
    re.I)

#: Descriptions that say nothing a reader could check against the body.
VAGUE_DESC_RE = re.compile(
    r"^\s*(?:general\s+)?(?:minor\s+)?(?:update[ds]?|revis(?:ed|ion)|changes?|"
    r"edits?|editorial(?: changes?)?|updated (?:the )?(?:document|procedure|sop)|"
    r"periodic review|see dcr|see change order|various(?: changes)?|misc\.?|"
    r"miscellaneous(?: changes)?)\s*\.?\s*$", re.I)

INITIAL_RE = re.compile(r"\b(initial|new (?:document|procedure|sop)|first (?:issue|release)|"
                        r"original (?:issue|release)|creat(?:ed|ion))\b", re.I)

CITED_SECTION_RE = re.compile(r"(?:\bsections?|§|\bsec\.|\bclause)\s*(\d+(?:\.\d+)*)", re.I)

MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}

LABEL_PREFIX_RE = re.compile(
    r"^(?:document\s+)?(?:title|name|subject|procedure|sop title)\s*[:\-]\s*", re.I)
NOT_TITLE_RE = re.compile(
    r"^(?:doc(?:ument)?\s*(?:no|number|id|#)\.?|rev(?:ision)?\.?|ver(?:sion)?\.?|"
    r"effective|issue|page|approved|owner|department|dept|classification|"
    r"confidential|proprietary|standard operating procedure|sop)\b", re.I)


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------


def squash(s):
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def parse_date(text):
    """A date from a revision-history cell, or None.

    Returns (date, ambiguous). "03/04/2024" could be 3 April or 4 March; it is
    read day-first only when the first number exceeds 12, otherwise flagged.
    """
    t = normalise(text or "")
    if not t:
        return None, False
    m = re.search(r"\b((?:19|20)\d{2})[-/.](\d{1,2})[-/.](\d{1,2})\b", t)
    if m:
        try:
            return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3))), False
        except ValueError:
            return None, False
    m = re.search(r"\b(\d{1,2})[-/\s.]*([A-Za-z]{3,9})\.?[-/\s.,]*((?:19|20)\d{2})\b", t)
    if m and m.group(2)[:3].lower() in MONTHS:
        try:
            return datetime.date(int(m.group(3)), MONTHS[m.group(2)[:3].lower()],
                                 int(m.group(1))), False
        except ValueError:
            return None, False
    m = re.search(r"\b([A-Za-z]{3,9})\.?\s+(\d{1,2}),?\s+((?:19|20)\d{2})\b", t)
    if m and m.group(1)[:3].lower() in MONTHS:
        try:
            return datetime.date(int(m.group(3)), MONTHS[m.group(1)[:3].lower()],
                                 int(m.group(2))), False
        except ValueError:
            return None, False
    m = re.search(r"\b(\d{1,2})[-/.](\d{1,2})[-/.]((?:19|20)\d{2})\b", t)
    if m:
        a, b, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        try:
            if a > 12:
                return datetime.date(y, b, a), False
            if b > 12:
                return datetime.date(y, a, b), False
            # Both readings valid: take month-first only to order entries, and
            # say the date is ambiguous.
            return datetime.date(y, a, b), a != b
        except ValueError:
            return None, False
    return None, False


def date_style(text):
    """How a date is written, as an example of the pattern, or None."""
    t = normalise(text or "")
    for rx, style in (
            (r"\b(?:19|20)\d{2}[-/.]\d{1,2}[-/.]\d{1,2}\b", "2025-02-11"),
            (r"\b\d{1,2}[A-Za-z]{3,9}(?:19|20)\d{2}\b", "11Feb2025"),
            (r"\b\d{1,2}[-/\s.]+[A-Za-z]{3,9}\.?[-/\s.,]+(?:19|20)\d{2}\b", "11 Feb 2025"),
            (r"\b[A-Za-z]{3,9}\.?\s+\d{1,2},?\s+(?:19|20)\d{2}\b", "Feb 11, 2025"),
            (r"\b\d{1,2}[-/.]\d{1,2}[-/.](?:19|20)\d{2}\b", "02/11/2025")):
        if re.search(rx, t):
            return style
    return None


def split_template(text):
    """(id, revision) of a template reference such as "Form-0001 Rev. 10"."""
    t = normalise((text or "").replace("|", " "))
    m = re.search(r"([A-Za-z]{1,6})[\s\-]?(\d{2,6})", t)
    if not m:
        return None, None
    tid = "%s-%s" % (m.group(1), m.group(2))
    r = re.search(r"(?:rev(?:ision)?\.?|ver(?:sion)?\.?|\br)\s*[:\-]?\s*([0-9A-Z.]+)",
                  t[m.end():], re.I)
    return tid, (r.group(1).strip(".").upper() if r else None)


#: A change that takes something out: the section it names may be gone.
REMOVAL_RE = re.compile(r"\b(?:remov|delet|retir|obsolet|eliminat|withdr[ae]w)\w*", re.I)


#: What a revision looks like: 3, 3.01, 3A, B, AB. A word such as "Draft" is not one.
REV_VALUE_RE = re.compile(r"^(?:\d+(?:\.\d+)*[A-Z]?|[A-Z]{1,2})$")


def rev_key(rev):
    """revision_sort_key, but only for values that look like revisions."""
    if not rev or not REV_VALUE_RE.match(str(rev).strip().upper()):
        return (-1, ())
    return revision_sort_key(rev)


def check(cid, area, name, result, evidence=None, note=None, **extra):
    row = {"id": cid, "area": area, "check": name, "result": result}
    if evidence:
        row["evidence"] = evidence
    if note:
        row["note"] = note
    row.update(extra)
    return row


def strip_template(text):
    """Text with the template / form reference removed: its id and revision
    are the template's, not the document's."""
    return TEMPLATE_RE.sub(" ", text or "")


def ids_in(text):
    return sorted(document_ids(text))


#: What an upload adds in front of a file name: "b84b4eee-SOP-0042 ...".
UPLOAD_PREFIX_RE = re.compile(r"^[0-9a-f]{8}-(?=\S)")
#: A revision in a file name: "Rev 3", "Rev.3", "_Rev3", "R3", "v3", "Ver 2.01".
FILE_REV_RE = re.compile(
    r"(?:^|[\s_\-.(])(?:rev(?:ision)?|ver(?:sion)?|v|r)[\s._\-]*"
    r"(\d+(?:\.\d+)?[A-Z]?|[A-Z])(?=$|[\s_\-.)])", re.I)
FILE_NOISE_RE = re.compile(
    r"\b(?:draft|final|clean|redline|tracked|copy|approved|signed|for review)\b|"
    r"\(\d+\)", re.I)


def parse_file_name(filename):
    """Document id, title and revision as the file name gives them."""
    name = os.path.basename(filename or "")
    stem = os.path.splitext(name)[0]
    stem = UPLOAD_PREFIX_RE.sub("", stem)
    flat = re.sub(r"[_]+", " ", stem)
    ids = ids_in(flat)
    rev = None
    m = FILE_REV_RE.search(flat)
    if m:
        rev = m.group(1).upper()
    title = flat
    for i in ids:
        title = title.replace(i, " ")
    if m:
        title = title.replace(m.group(0), " ")
    noise = [n.group(0) for n in FILE_NOISE_RE.finditer(title)]
    title = FILE_NOISE_RE.sub(" ", title)
    title = normalise(re.sub(r"[\-–,;:()\[\]]+", " ", title))
    return {"name": name, "stem": stem, "ids": ids, "revision": rev,
            "title": title or None, "noise": noise}


def revs_in(text):
    return sorted({m.group(1).upper() for m in REV_RE.finditer(text or "")})


def part_label(p):
    kind = {"default": "header", "first_page": "first-page header",
            "even_page": "even-page header", "running": "running header"}.get(p["type"], p["type"])
    if p.get("section"):
        kind += " (section %d)" % (p["section"] + 1)
    return kind


def header_title_candidates(text):
    """Title-like strings in a header part: not ids, revisions, dates, labels."""
    out = []
    for chunk in re.split(r"[|\n]", text or ""):
        c = normalise(chunk)
        c = LABEL_PREFIX_RE.sub("", c)
        if len(c) < 6:
            continue
        if DOC_ID_RE.fullmatch(c) or REV_RE.fullmatch(c) or TYPED_PAGE_RE.search(c):
            continue
        if NOT_TITLE_RE.match(c) and len(c.split()) <= 4:
            continue
        if parse_date(c)[0] and len(c) < 25:
            continue
        stripped = normalise(REV_RE.sub("", DOC_ID_RE.sub("", c)).strip(" -–|:,"))
        if len(stripped) >= 6 and re.search(r"[A-Za-z]{3}", stripped):
            out.append(stripped)
    return out


def header_full_titles(text):
    """Header cells that name the document in full: "WI-7.4.3-01 - TITLE"."""
    out = []
    for chunk in re.split(r"[|\n]", text or ""):
        c = normalise(chunk)
        rest = normalise(DOC_ID_RE.sub("", c)).strip(" -\u2013|:,")
        if DOC_ID_RE.search(c) and len(rest) >= 6 and not REV_RE.search(rest):
            out.append(c)
    return out


# --------------------------------------------------------------------------
# Revision history
# --------------------------------------------------------------------------


def find_revision_history(sections):
    """Locate the revision history table among the body tables and read it.

    Prefers a table under a "Revision History" heading; otherwise the best
    table whose header row names a revision column and a description column.
    """
    best = None
    for s_index, s in enumerate(sections):
        in_rh = bool(re.search(r"revision|change history|document history|version history",
                               s.get("title") or s.get("heading") or "", re.I))
        for t_index, rows in enumerate(s.get("tables") or []):
            if len(rows) < 2:
                continue
            for h in range(min(3, len(rows) - 1)):
                head = [normalise(c).lower() for c in rows[h]]
                cols = {}
                for i, c in enumerate(head):
                    if not c:
                        continue
                    if "rev" not in cols and REV_COL.search(c) and not DESC_COL.search(c):
                        cols["rev"] = i
                    elif "date" not in cols and DATE_COL.search(c):
                        cols["date"] = i
                    elif "dcr" not in cols and DCR_COL.search(c) and not re.search(
                            r"descr|summary|reason|detail|nature", c):
                        cols["dcr"] = i
                    elif "author" not in cols and AUTHOR_COL.search(c):
                        cols["author"] = i
                    elif "description" not in cols and DESC_COL.search(c):
                        cols["description"] = i
                if "rev" not in cols or ("description" not in cols and "date" not in cols):
                    continue
                score = len(cols) * 100 + len(rows) + (1000 if in_rh else 0)
                if best is None or score > best["score"]:
                    best = {"score": score, "section_index": s_index, "table_index": t_index,
                            "header_row_index": h, "columns": cols, "header_row": rows[h],
                            "rows": rows, "section": s}
                break
    if best is None:
        return None

    entries = []
    for r in range(best["header_row_index"] + 1, len(best["rows"])):
        cells = best["rows"][r]
        if not any(normalise(c) for c in cells):
            continue

        def get(key, cells=cells):
            i = best["columns"].get(key)
            return normalise(cells[i]) if i is not None and i < len(cells) else ""

        rev_raw = get("rev")
        m = REV_RE.search(rev_raw) if rev_raw else None
        rev = (m.group(1) if m else rev_raw).upper() or None
        date_raw = get("date")
        date, ambiguous = parse_date(date_raw)
        entries.append({
            "row": r, "rev_raw": rev_raw, "rev": rev,
            "date_raw": date_raw, "date": date.isoformat() if date else None,
            "date_ambiguous": ambiguous,
            "author": get("author"), "dcr": get("dcr"), "description": get("description"),
        })

    ranked = [e for e in entries if rev_key(e["rev"])[0] >= 0]
    latest = max(ranked, key=lambda e: rev_key(e["rev"])) if ranked else (
        entries[-1] if entries else None)
    s = best["section"]
    return {
        "section": "%s %s" % (s.get("number") or "", s.get("title") or s.get("heading") or ""),
        "header_row": best["header_row"],
        "columns": {k: best["header_row"][v] for k, v in best["columns"].items()},
        "entries": entries,
        "latest": latest,
    }


# --------------------------------------------------------------------------
# The checks
# --------------------------------------------------------------------------


def run(raw, document, sections, today=None, filename=None, strict_template=False,
        conventions=None):
    """All file-name, header, footer and revision-history checks for one document.

    strict_template: the company template requires a controlled-copy statement
    and a template id in the footer, so their absence is a FAIL, not a REVIEW.
    conventions: the company conventions (assets/pillar-conventions.json) as a
    dict; None loads the file; False judges the document without them.
    """
    today = today or datetime.date.today()
    conv = load_conventions() if conventions is None else (conventions or None)
    conv_header = (conv or {}).get("header") or {}
    conv_footer = (conv or {}).get("footer") or {}
    conv_file = (conv or {}).get("file_name") or {}
    if conv_footer.get("required"):
        strict_template = True
    props = raw.get("custom_properties") or {}
    fmt = raw["format"]
    headers = raw.get("headers") or []
    footers = raw.get("footers") or []
    checks = []
    rh = find_revision_history(raw["sections"])
    latest = rh["latest"] if rh else None
    section_numbers = {(s.get("number") or "").rstrip(".") for s in sections if s.get("number")}
    section_numbers |= {n[:-2] for n in section_numbers if n.endswith(".0")}

    no_pages = fmt == "markdown"
    no_pages_note = ("This file is a %s export: it has no page header or footer. Ask for "
                     "the controlled .docx or .pdf; do not report this as passed." % fmt)

    header_text = "\n".join(h["text"] for h in headers)
    footer_text = "\n".join(f["text"] for f in footers)
    body_front = "\n".join(
        "\n".join(s.get("paragraphs") or []) for s in raw["sections"][:2])
    fname = parse_file_name(filename)
    file_ids = fname["ids"]

    # ------------------------------------------------------------ header
    if no_pages:
        checks.append(check("HDR-1", "Header", "Page header present", "REVIEW",
                            note=no_pages_note))
    elif not headers:
        checks.append(check("HDR-1", "Header", "Page header present", "FAIL",
                            note="No page header was found in any header part. ISO 13485 "
                                 "4.2.4 requires documents to be identified; the header is "
                                 "where the template puts the identification."))
    else:
        checks.append(check("HDR-1", "Header", "Page header present", "PASS",
                            evidence=["%s: %s" % (part_label(h), normalise(h["text"])[:160])
                                      for h in headers]))

    # Document id: one id, the same in every header part, footer and file name.
    if headers:
        per_part = {part_label(h): ids_in(h["text"]) for h in headers}
        all_ids = sorted({i for v in per_part.values() for i in v})
        footer_ids = ids_in(strip_template(footer_text))
        problems = []
        if len(all_ids) > 1:
            problems.append("the header parts carry different document ids: %s" % per_part)
        for where, ids in (("footer", footer_ids), ("file name", file_ids)):
            if all_ids and ids and not set(ids) & set(all_ids):
                problems.append("the %s carries %s, the header %s" % (where, ", ".join(ids),
                                                                      ", ".join(all_ids)))
        missing_parts = [k for k, v in per_part.items() if not v]
        if problems:
            res = "FAIL"
        elif not all_ids:
            res = "REVIEW"
            problems.append("no document id of the form ABC-0000 was read from the header")
        else:
            res = "PASS"
        note = "; ".join(problems) or None
        if res == "PASS" and missing_parts and len(per_part) > 1:
            note = "Not every header part carries the id: %s." % ", ".join(missing_parts)
            res = "FAIL"
        checks.append(check("HDR-2", "Header", "Document id in header", res,
                            evidence=["%s: %s" % (k, ", ".join(v) or "(none)")
                                      for k, v in per_part.items()],
                            note=note, header_ids=all_ids, footer_ids=footer_ids,
                            file_name_ids=file_ids))
    else:
        checks.append(check("HDR-2", "Header", "Document id in header", "REVIEW",
                            note=no_pages_note if no_pages else "No header to read.",
                            file_name_ids=file_ids))

    # Title: header title against the document's own title, part by part.
    own_title = raw.get("title_paragraph")
    core_title = raw.get("core_title")
    if headers:
        per_part = {part_label(h): header_title_candidates(h["text"]) for h in headers}
        compare_to = [t for t in (own_title, core_title) if t]

        def agrees(cands, target):
            return any(squash(c) and squash(target) and
                       (squash(c) in squash(target) or squash(target) in squash(c))
                       for c in cands)

        disagreeing = []
        if own_title:
            disagreeing = [k for k, v in per_part.items() if v and not agrees(v, own_title)]
        # Header parts against one another: a wrong title often hides on the
        # first-page header only.
        titled = {k: v for k, v in per_part.items() if v}
        cross = []
        keys = list(titled)
        for i in range(1, len(keys)):
            if not agrees(titled[keys[i]], max(titled[keys[0]], key=len)):
                cross.append("%s vs %s" % (keys[0], keys[i]))
        evidence = ["%s: %s" % (k, " / ".join(v) or "(no title read)")
                    for k, v in per_part.items()]
        if own_title:
            evidence.append("title on page 1: %s" % own_title)
        if core_title:
            evidence.append("Word title property: %s" % core_title)
        if not titled:
            res, note = "REVIEW", "No title could be read from the page header."
        elif cross:
            res, note = "FAIL", "The header parts name the document differently: %s." % "; ".join(cross)
        elif not compare_to and props.get(conv_header.get("title_property") or "##TITLE##"):
            # No title on page 1: the eQMS title property is what the header
            # title field is drawn from, and what it must still agree with.
            prop_name = conv_header.get("title_property") or "##TITLE##"
            eqms_title = props[prop_name]
            evidence.append("eQMS title property %s: %s" % (prop_name, eqms_title))
            stale = [part_label(h) for h in headers
                     if header_title_candidates(h["text"])
                     and squash(eqms_title) not in squash(h["text"])]
            if stale:
                res, note = "FAIL", (
                    "The header title differs from the eQMS title property in: %s. If the "
                    "header title is a field it is stale (update fields); otherwise one of "
                    "the two is wrong." % ", ".join(stale))
            else:
                res, note = "PASS", (
                    "The header title agrees with the eQMS title property. The template has "
                    "no separate title on page 1.")
        elif not compare_to and conv_header.get("title_on_page_1") is False:
            res, note = "N/A", ("The template has no title on page 1 and the file carries no "
                                "eQMS title property. FN-2 compares the header title with the "
                                "file name.")
        elif not compare_to:
            res, note = "REVIEW", ("The header is the only place the document names itself "
                                   "(no title on page 1, no Word title property). Read it "
                                   "and confirm it fits the document's scope.")
        elif disagreeing:
            res, note = "FAIL", ("The header title differs from the title on page 1 in: %s."
                                 % ", ".join(disagreeing))
        else:
            res, note = "PASS", ("The automated match ignores case and punctuation; compare "
                                 "the wording yourself.")
        checks.append(check("HDR-3", "Header", "Header title matches the document title", res,
                            evidence=evidence, note=note))
        if core_title and own_title and not agrees([core_title], own_title):
            checks.append(check("HDR-3b", "Header", "Word title property matches", "FAIL",
                                evidence=["Word title property: %s" % core_title,
                                          "title on page 1: %s" % own_title],
                                note="The file's Title property is stale. It shows in search "
                                     "results and some eQMS indexes; minor, but fix it."))
    else:
        checks.append(check("HDR-3", "Header", "Header title matches the document title",
                            "REVIEW", note=no_pages_note if no_pages else "No header to read."))

    # Revision in the header: labelled, or a bare cell the history corroborates.
    header_rev, rev_conf, rev_note = None, "not found", None
    if headers:
        per_part = {part_label(h): revs_in(h["text"]) for h in headers}
        labelled = sorted({r for v in per_part.values() for r in v})
        if len(labelled) > 1:
            rev_conf = "conflict"
        elif labelled:
            header_rev, rev_conf = labelled[0], "labelled"
        else:
            bare = []
            for h in headers:
                page_cells = {normalise(c) for c in h.get("page_field_cells") or []}
                for cell in re.split(r"[|\n]", h["text"] or ""):
                    c = normalise(cell)
                    if c and c not in page_cells and re.fullmatch(r"\d{1,2}(?:\.\d{1,2})?|[A-Z]", c):
                        bare.append(c.upper())
            hist = {e["rev"] for e in (rh["entries"] if rh else []) if e["rev"]}
            for c in bare:
                if c in hist or (latest and major_revision(c) == major_revision(latest["rev"])):
                    header_rev, rev_conf = c, "inferred-corroborated"
                    break
            if header_rev is None and bare:
                rev_conf = "uncorroborated"
                rev_note = "Bare value(s) %s in the header; the revision history does not " \
                           "confirm any of them as a revision." % sorted(set(bare))
        if rev_conf == "conflict":
            res, note = "FAIL", "The header parts give different revisions: %s." % per_part
        elif rev_conf == "labelled":
            missing = [k for k, v in per_part.items() if not v]
            res = "FAIL" if missing and len(per_part) > 1 else "PASS"
            note = ("Not every header part shows the revision: %s." % ", ".join(missing)
                    if res == "FAIL" else None)
        elif rev_conf == "inferred-corroborated":
            res, note = "PASS", ("The header shows the revision as a bare value with no "
                                 "'Rev' label; the revision history corroborates it. "
                                 "Consider labelling it in the template.")
        else:
            res, note = "REVIEW", rev_note or "No revision could be read from the header."
        checks.append(check("HDR-4", "Header", "Revision shown in header", res,
                            evidence=["%s: %s" % (k, ", ".join(v) or "(none labelled)")
                                      for k, v in per_part.items()],
                            note=note, header_revision=header_rev, confidence=rev_conf))
    else:
        checks.append(check("HDR-4", "Header", "Revision shown in header", "REVIEW",
                            note=no_pages_note if no_pages else "No header to read."))

    # Header revision against the latest revision-history entry.
    hist_rev = latest["rev"] if latest else None
    if header_rev is None or hist_rev is None:
        why = []
        if header_rev is None:
            why.append("no header revision could be read"
                       + (" (%s)" % rev_conf if rev_conf not in ("not found",) else ""))
        if hist_rev is None:
            why.append("no revision history entry could be read")
        checks.append(check("HDR-5", "Header", "Header revision = latest revision history entry",
                            "REVIEW", note="; ".join(why) + ".",
                            header_revision=header_rev, history_latest=hist_rev))
    else:
        exact = header_rev == hist_rev
        major = major_revision(header_rev) == major_revision(hist_rev)
        res = "PASS" if (exact or major) else "FAIL"
        note = None
        if res == "PASS" and not exact:
            note = ("Header Rev %s, latest entry Rev %s: the major revisions agree. If your "
                    "convention puts only the major revision in the header this is not a "
                    "finding; confirm the convention." % (header_rev, hist_rev))
        elif res == "FAIL":
            note = ("The header says Rev %s but the latest revision history entry is Rev %s "
                    "(ISO 13485 4.2.4: current revision status identified)."
                    % (header_rev, hist_rev))
        checks.append(check("HDR-5", "Header", "Header revision = latest revision history entry",
                            res, evidence=["header: Rev %s" % header_rev,
                                           "revision history latest: Rev %s (%s)"
                                           % (hist_rev, latest["rev_raw"])],
                            note=note, header_revision=header_rev, history_latest=hist_rev,
                            exact_match=exact))

    # Page x of y.
    if no_pages:
        checks.append(check("HDR-6", "Header", "Page x of y", "REVIEW", note=no_pages_note))
    else:
        parts = headers + footers
        fields = set()
        for p in parts:
            fields |= set(p.get("fields") or [])
        typed = [normalise(m.group(0)) for p in parts for m in TYPED_PAGE_RE.finditer(p["text"])]
        if fmt == "docx":
            if {"PAGE", "NUMPAGES"} <= fields or {"PAGE", "SECTIONPAGES"} <= fields:
                res, note = "PASS", None
            elif "PAGE" in fields:
                res, note = "FAIL", ("A PAGE field exists but no NUMPAGES field: the page "
                                     "number has no total ('Page x of y').")
            elif typed:
                res, note = "FAIL", ("'%s' is typed text, not a PAGE/NUMPAGES field: it will "
                                     "not renumber." % typed[0])
            else:
                res, note = "REVIEW", "No page numbering was found in the header or footer."
            checks.append(check("HDR-6", "Header", "Page x of y", res,
                                evidence=["fields: %s" % (", ".join(sorted(fields)) or "none")],
                                note=note))
        else:
            running = [normalise(p["text"]) for p in parts]
            has = any(PAGE_PATTERN_RE.search(t) for t in running) or bool(
                raw.get("page_numbers_seen"))
            checks.append(check("HDR-6", "Header", "Page x of y",
                                "PASS" if has else "REVIEW",
                                note=None if has else "No 'Page x of y' was read on the pages."))

    # Effective date somewhere in the header or footer.
    eff = None
    m = EFFECTIVE_RE.search(header_text + "\n" + footer_text) if not no_pages else None
    if m:
        eff = m.group(1)
    if no_pages:
        checks.append(check("HDR-7", "Header", "Effective date shown", "REVIEW",
                            note=no_pages_note))
    else:
        in_eqms = conv_header.get("effective_date_in_document") is False
        checks.append(check("HDR-7", "Header", "Effective date shown",
                            "PASS" if eff else ("N/A" if in_eqms else "REVIEW"),
                            evidence=["effective date: %s" % eff] if eff else None,
                            note=None if eff else (
                                "The template shows no effective date in the document; the "
                                "eQMS (%s) holds it." % (conv.get("eqms") or "eQMS")
                                if in_eqms else
                                "No effective date in the header or footer. Many templates "
                                "show it on the approval page or in the eQMS instead; confirm "
                                "where yours does.")))

    # eQMS properties stored in the file against the header.
    num_prop = props.get(conv_header.get("number_property") or "##NUMBER##")
    rev_prop = props.get(conv_header.get("revision_property") or "##REVISION##")
    if headers and (num_prop or rev_prop):
        ev, problems, res = [], [], "PASS"
        if num_prop:
            ev.append("eQMS number property: %s" % num_prop)
            h_ids8 = ids_in(header_text)
            ev.append("header id: %s" % (", ".join(h_ids8) or "(none)"))
            if h_ids8 and not set(ids_in(num_prop)) & set(h_ids8):
                res = "FAIL"
                problems.append("the header names %s, the eQMS number property %s"
                                % (", ".join(h_ids8), num_prop))
        if rev_prop and header_rev:
            pub = props.get("##DATE_PUBLISHED##")
            ev.append("eQMS revision property: %s%s" % (rev_prop, " (published %s)" % pub
                                                         if pub else ""))
            ev.append("header: Rev %s" % header_rev)
            a, b = major_revision(rev_prop), major_revision(header_rev)
            try:
                gap = int(b) - int(a)
            except (TypeError, ValueError):
                gap = None
            if gap is None:
                if str(a) != str(b) and res == "PASS":
                    res = "REVIEW"
                    problems.append("the eQMS revision property (%s) and the header (Rev %s) "
                                    "differ" % (rev_prop, header_rev))
            elif gap < 0:
                res = "FAIL"
                problems.append("the header (Rev %s) is behind the revision the eQMS stored "
                                "in the file (%s)" % (header_rev, rev_prop))
            elif gap > 1:
                if res == "PASS":
                    res = "REVIEW"
                problems.append(
                    "the file still carries the eQMS properties of Rev %s; the header says "
                    "Rev %s. The eQMS rewrites them on publication, so this is not a defect "
                    "by itself - confirm the draft was started from the current published "
                    "revision (Rev %d), not from an older copy" % (rev_prop, header_rev,
                                                                   int(b) - 1))
            elif gap == 1:
                problems.append("the file carries the properties of the published Rev %s and "
                                "the header says Rev %s: as expected for the next revision"
                                % (rev_prop, header_rev))
        checks.append(check("HDR-8", "Header", "eQMS properties in the file agree with the header",
                            res, evidence=ev, note="; ".join(problems) or None,
                            eqms_revision=rev_prop, eqms_number=num_prop))

    # ------------------------------------------------------------ file name
    # The file name is what the eQMS, the change order and the reader see
    # first. It has to name the same document, title and revision as the header.
    area = "File name"
    h_ids_all = ids_in(header_text)
    h_titles = []
    for h in headers:
        h_titles.extend(header_title_candidates(h["text"]))
    if not fname["name"]:
        checks.append(check("FN-1", area, "File name carries the document id", "REVIEW",
                            note="No file name was given."))
    else:
        ev = ["file name: %s" % fname["name"]]
        if not fname["ids"]:
            checks.append(check("FN-1", area, "File name carries the document id", "FAIL",
                                evidence=ev,
                                note="The file name carries no document id of the form "
                                     "ABC-0000. If the upload renamed the file, re-run with "
                                     "--name \"<the real file name>\"."))
        elif not h_ids_all:
            checks.append(check("FN-1", area, "File name carries the document id", "REVIEW",
                                evidence=ev + ["file name id: %s" % ", ".join(fname["ids"])],
                                note=(no_pages_note if no_pages else
                                      "No document id was read from the header to compare.")))
        else:
            same = set(fname["ids"]) & set(h_ids_all)
            checks.append(check(
                "FN-1", area, "File name carries the document id", "PASS" if same else "FAIL",
                evidence=ev + ["file name id: %s" % ", ".join(fname["ids"]),
                               "header id: %s" % ", ".join(h_ids_all)],
                note=None if same else "The file name and the header name different documents."))

        # Title: the header title and the file name title must be the same words.
        want = own_title or (max(h_titles, key=len) if h_titles else None)
        if not fname["title"]:
            checks.append(check("FN-2", area, "File name title = header title", "REVIEW",
                                evidence=ev, note="The file name carries no title, only an id."))
        elif not h_titles:
            checks.append(check("FN-2", area, "File name title = header title", "REVIEW",
                                evidence=ev + ["file name title: %s" % fname["title"]],
                                note=(no_pages_note if no_pages else
                                      "No title was read from the header to compare.")))
        else:
            exact = any(squash(fname["title"]) == squash(t) for t in h_titles)
            partial = any(squash(fname["title"]) in squash(t) or squash(t) in squash(fname["title"])
                          for t in h_titles if squash(t))
            full = [t for h in headers for t in header_full_titles(h["text"])]
            stem = normalise(re.sub(r"_+", " ", fname["stem"]))
            if (exact and conv_file.get("equals_header_title") and full
                    and not fname["revision"] and not fname["noise"]):
                # The convention: the file name is the header title, to the letter.
                if stem in full:
                    res, note = "PASS", ("The file name is the header title, character for "
                                         "character (underscores read as spaces).")
                else:
                    res, note = "REVIEW", (
                        "Same words, but not the same string: file name \"%s\", header "
                        "\"%s\". The file name must be the header title exactly; check "
                        "capitals, hyphens and spacing (an upload can change them)."
                        % (stem, full[0]))
            elif exact:
                res, note = "PASS", ("The match ignores case, spaces and punctuation; compare "
                                     "the wording yourself.")
            elif partial:
                res, note = "FAIL", ("One is a shortened form of the other. The file name and "
                                     "the header title must be the same.")
            else:
                res, note = "FAIL", "The file name and the header give different titles."
            checks.append(check("FN-2", area, "File name title = header title", res,
                                evidence=ev + ["file name title: %s" % fname["title"],
                                               "header title: %s" % " / ".join(h_titles)],
                                note=note))

        # Revision, when the file name states one.
        target = header_rev or (latest["rev"] if latest else None)
        if not fname["revision"]:
            checks.append(check("FN-3", area, "File name revision = header revision", "N/A",
                                note="The file name states no revision."))
        elif not target:
            checks.append(check("FN-3", area, "File name revision = header revision", "REVIEW",
                                evidence=ev + ["file name revision: %s" % fname["revision"]],
                                note="No header or revision history revision to compare."))
        else:
            ok = (fname["revision"] == target
                  or major_revision(fname["revision"]) == major_revision(target))
            res, note = ("PASS" if ok else "FAIL"), None
            if ok and conv_file.get("carries_revision") is False:
                res = "REVIEW"
                note = ("The convention is \"%s\" with no revision in the file name. Confirm "
                        "the name the file will be published under."
                        % (conv_file.get("pattern") or "<document id> - <TITLE>"))
            checks.append(check(
                "FN-3", area, "File name revision = header revision", res,
                evidence=ev + ["file name revision: %s" % fname["revision"],
                               "%s revision: %s" % ("header" if header_rev else
                                                    "revision history", target)],
                note=note))
        if fname["noise"]:
            checks.append(check("FN-4", area, "File name free of draft markers", "FAIL",
                                evidence=ev + ["marker: %s" % ", ".join(fname["noise"])],
                                note="A file to be published should not be named draft, copy, "
                                     "redline or similar."))

    # ------------------------------------------------------------ footer
    if no_pages:
        for cid, name in (("FTR-1", "Page footer present"),
                          ("FTR-2", "Controlled-copy statement"),
                          ("FTR-3", "Template / form id"),
                          ("FTR-4", "Footer agrees with header")):
            checks.append(check(cid, "Footer", name, "REVIEW", note=no_pages_note))
    else:
        words = re.sub(r"[|\s\d]+", " ", footer_text).strip()
        if not footers:
            checks.append(check("FTR-1", "Footer", "Page footer present", "FAIL",
                                note="No page footer was found. The template's footer usually "
                                     "carries the controlled-copy statement and template id."))
        elif len(words) < 3:
            checks.append(check("FTR-1", "Footer", "Page footer present", "REVIEW",
                                note="A footer exists but holds no readable text, only page "
                                     "fields. Check by eye."))
        else:
            checks.append(check("FTR-1", "Footer", "Page footer present", "PASS",
                                evidence=["%s: %s" % (part_label(f).replace("header", "footer"),
                                                      normalise(f["text"])[:160])
                                          for f in footers]))
        blob = footer_text + "\n" + header_text
        m = CONTROLLED_RE.search(blob)
        absent = "FAIL" if (strict_template and fmt == "docx") else "REVIEW"
        want = conv_footer.get("controlled_copy_statement")
        res2, note2 = ("PASS" if m else absent), None
        if not m:
            note2 = ("No controlled / uncontrolled-copy statement was found in the footer or "
                     "header. " + ("The template requires one." if absent == "FAIL" else
                                   "Confirm whether the template requires one."))
        elif want and squash(want) not in squash(blob):
            res2 = "REVIEW"
            note2 = ("A statement is there, but not in the template's words (\"%s\"). Check "
                     "the footer was not retyped." % want)
        checks.append(check("FTR-2", "Footer", "Controlled-copy statement", res2,
                            evidence=["'%s'" % m.group(0)] if m else None, note=note2))
        m = TEMPLATE_RE.search(blob)
        tpl = conv_footer.get("template")
        res3, note3, extra3 = ("PASS" if m else absent), None, {}
        if not m:
            note3 = ("No template or form id was found in the footer. " + (
                "The template requires one." if absent == "FAIL" else
                "Confirm whether the template puts one there."))
        elif not tpl:
            note3 = "Confirm it is the current template revision; the file cannot tell you that."
        else:
            fid, frev = split_template(m.group(1) or m.group(2) or m.group(0))
            known = [tpl] + list(conv_footer.get("other_templates") or [])
            hit = next((k for k in known if squash(k["id"]) == squash(fid)), None)
            extra3 = {"template_id": fid, "template_revision": frev}
            asof = conv.get("confirmed") or "the date in the conventions file"
            if hit is None:
                res3 = "REVIEW"
                note3 = ("%s is not a template the conventions file knows (it lists %s). "
                         "Confirm it is a current template for this document type."
                         % (fid, ", ".join("%s Rev. %s" % (k["id"], k["revision"])
                                           for k in known)))
            elif not frev:
                res3 = "REVIEW"
                note3 = ("The footer names %s without a revision; the current one is Rev. %s."
                         % (fid, hit["revision"]))
            elif frev.lstrip("0") == str(hit["revision"]).lstrip("0"):
                note3 = ("%s Rev. %s is the current template (conventions file, confirmed %s)."
                         % (hit["id"], hit["revision"], asof))
            else:
                res3 = "FAIL"
                note3 = ("The footer says %s Rev. %s; the current template is %s Rev. %s "
                         "(conventions file, confirmed %s). Move the document onto the current "
                         "template, or update the conventions file if the template has been "
                         "revised since." % (fid, frev, hit["id"], hit["revision"], asof))
        checks.append(check("FTR-3", "Footer", "Template / form id", res3,
                            evidence=["'%s'" % normalise(m.group(0).replace("|", " "))]
                            if m else None, note=note3, **extra3))
        # A template id in the footer is not the document id: leave it out.
        f_ids_doc = ids_in(strip_template(footer_text))
        f_revs_doc = revs_in(strip_template(footer_text))
        h_ids, h_revs = ids_in(header_text), revs_in(header_text)
        conflicts = []
        if f_ids_doc and h_ids and not set(f_ids_doc) & set(h_ids):
            conflicts.append("document id: footer %s, header %s" % (f_ids_doc, h_ids))
        if f_revs_doc and h_revs and set(f_revs_doc) != set(h_revs):
            conflicts.append("revision: footer %s, header %s" % (f_revs_doc, h_revs))
        if conflicts:
            res = "FAIL"
        elif f_ids_doc or f_revs_doc:
            res = "PASS"
        else:
            res = "N/A"
        checks.append(check("FTR-4", "Footer", "Footer agrees with header", res,
                            note="; ".join(conflicts) if conflicts else (
                                "The footer carries no document id or revision of its own."
                                if res == "N/A" else None)))

    # ------------------------------------------------------------ revision history
    area = "Revision history"
    if rh is None:
        checks.append(check("REV-1", area, "Revision history table present", "FAIL",
                            note="No table with a revision column was found. ISO 13485 4.2.4 "
                                 "requires the current revision status and the changes to be "
                                 "identified."))
    else:
        entries = rh["entries"]
        checks.append(check("REV-1", area, "Revision history table present",
                            "PASS" if entries else "FAIL",
                            evidence=["%s: columns %s, %d entr%s" % (
                                rh["section"].strip(), " | ".join(rh["header_row"]),
                                len(entries), "y" if len(entries) == 1 else "ies")],
                            note=None if entries else "The table has no entries."))

        cols = rh["columns"]
        missing = [k for k in ("date", "description") if k not in cols]
        soft = [k for k in ("author",) if k not in cols]
        res = "FAIL" if missing else ("REVIEW" if soft else "PASS")
        note = []
        if missing:
            note.append("no %s column" % " or ".join(missing))
        if soft:
            note.append("no author / approver column - confirm the template does not "
                        "require one")
        checks.append(check("REV-2", area, "Columns: revision, date, description, author", res,
                            evidence=["%s -> %s" % (k, v) for k, v in cols.items()],
                            note="; ".join(note) or None))

        # Revisions: unique, in one order.
        revs = [e["rev"] for e in entries]
        dup = sorted({r for r in revs if r and revs.count(r) > 1})
        keys = [rev_key(r) for r in revs if rev_key(r)[0] >= 0]
        schemes = {k[0] for k in keys}
        asc = all(keys[i] < keys[i + 1] for i in range(len(keys) - 1))
        desc = all(keys[i] > keys[i + 1] for i in range(len(keys) - 1))
        unranked = [e["rev_raw"] for e in entries if rev_key(e["rev"])[0] < 0]
        gaps = []
        if schemes == {1} and keys:
            majors = sorted({k[1][0] for k in keys})
            gaps = [n for n in range(majors[0], majors[-1] + 1) if n not in majors]
        problems = []
        if dup:
            problems.append("revision listed more than once: %s" % ", ".join(dup))
        if len(schemes) > 1:
            problems.append("numeric and letter revisions mixed")
        elif keys and not (asc or desc):
            problems.append("entries are not in revision order: %s" % ", ".join(
                r for r in revs if r))
        if problems:
            res = "FAIL"
        elif unranked:
            res = "FAIL" if latest and latest["rev_raw"] in unranked else "REVIEW"
            problems.append("not a revision: %s" % ", ".join(repr(u) for u in unranked))
        elif gaps:
            res = "REVIEW"
            problems.append("no entry for revision %s - withdrawn, or missing?"
                            % ", ".join(str(g) for g in gaps))
        else:
            res = "PASS"
        checks.append(check("REV-3", area, "Revisions unique and in sequence", res,
                            evidence=["revisions in table order: %s"
                                      % ", ".join(e["rev_raw"] or "(blank)" for e in entries)],
                            note="; ".join(problems) or None))

        # Every entry complete.
        blanks = []
        for e in entries:
            field = {"rev": "rev_raw", "date": "date_raw"}
            # The change-order column is REV-8's: not counted twice.
            empty = [k for k in ("rev", "date", "description", "author")
                     if (k in cols or k == "rev") and not e.get(field.get(k, k))]
            if empty:
                blanks.append("Rev %s: no %s" % (e["rev_raw"] or "?", ", ".join(empty)))
        checks.append(check("REV-4", area, "Every entry complete", "FAIL" if blanks else "PASS",
                            evidence=blanks or None))

        # Dates: readable, chronological with the revisions, not in the future.
        problems, res = [], "PASS"
        dated = [(rev_key(e["rev"]), e) for e in entries if e["date"]]
        unreadable = [e for e in entries if e["date_raw"] and not e["date"]]
        ambiguous = [e for e in entries if e["date_ambiguous"]]
        ordered = sorted(dated, key=lambda x: x[0])
        for (ka, a), (kb, b) in zip(ordered, ordered[1:]):
            if b["date"] < a["date"]:
                problems.append("Rev %s is dated %s, before Rev %s (%s)"
                                % (b["rev_raw"], b["date_raw"], a["rev_raw"], a["date_raw"]))
                # The entry being approved must be right; an old entry's date
                # is a correction to propose, not a reason to stop.
                if b is latest:
                    res = "FAIL"
                elif res == "PASS":
                    res = "REVIEW"
        future = [e for e in entries if e["date"] and e["date"] > today.isoformat()]
        for e in future:
            problems.append("Rev %s is dated %s, after today (%s)"
                            % (e["rev_raw"], e["date_raw"], today.isoformat()))
            res = "FAIL"
        if res == "REVIEW":
            problems.append("an earlier entry's date is wrong: correct it in this revision "
                            "and say so in the new entry")
        if unreadable:
            problems.append("not a date: %s" % ", ".join(
                "Rev %s '%s'" % (e["rev_raw"], e["date_raw"]) for e in unreadable))
            if latest in unreadable:
                res = "FAIL"
            elif res == "PASS":
                res = "REVIEW"
        if ambiguous:
            problems.append("day/month order cannot be told from the date itself: %s - "
                            "use an unambiguous format such as 2025-03-04 or 04-Mar-2025"
                            % ", ".join(e["date_raw"] for e in ambiguous))
            if res == "PASS":
                res = "REVIEW"
        if not dated and not unreadable:
            res = "REVIEW" if "date" not in cols else "FAIL"
            problems.append("no dates")
        styles = []
        for e in entries:
            st = date_style(e["date_raw"])
            if st and st not in styles:
                styles.append(st)
        if len(styles) > 1:
            problems.append("recommendation - the dates are written %d ways (%s); use one "
                            "format" % (len(styles), ", ".join(styles)))
        checks.append(check("REV-5", area, "Dates valid and in order", res,
                            evidence=["%s: %s" % (e["rev_raw"], e["date_raw"] or "(blank)")
                                      for e in entries],
                            note="; ".join(problems) or None, date_formats=styles))

        # The eQMS stamped the file when it published a revision: that
        # revision's history date cannot be later, or long before.
        pub_rev = props.get("##REVISION##")
        pub_date = parse_date(props.get("##DATE_PUBLISHED##") or "")[0]
        pub_entry = next((e for e in entries if pub_rev and e["rev"] == str(pub_rev).upper()),
                         None)
        if pub_entry and pub_date and pub_entry["date"]:
            hist = datetime.date.fromisoformat(pub_entry["date"])
            days = (pub_date - hist).days
            ev = ["revision history: Rev %s dated %s" % (pub_entry["rev_raw"],
                                                         pub_entry["date_raw"]),
                  "eQMS: Rev %s published %s" % (pub_rev, props.get("##DATE_PUBLISHED##"))]
            if days < 0:
                res, note = ("FAIL" if pub_entry is latest else "REVIEW"), (
                    "The revision history dates Rev %s after the eQMS published it."
                    % pub_entry["rev_raw"])
            elif days > 120:
                res, note = "REVIEW", (
                    "The revision history dates Rev %s %d days before the eQMS published it "
                    "(%s). Check the year and the month of the history date."
                    % (pub_entry["rev_raw"], days, pub_date.isoformat()))
            else:
                res, note = "PASS", None
            checks.append(check("REV-11", area,
                                "History date agrees with the eQMS publication date",
                                res, evidence=ev, note=note))

        # The latest entry must be approvable as written.
        if latest:
            hits = []
            for k in ("rev_raw", "date_raw", "author", "dcr", "description"):
                v = latest.get(k) or ""
                m = DRAFT_RE.search(v)
                if m and not (k == "description" and m.group(0).lower() == "n/a"):
                    hits.append("%s: '%s'" % (k.replace("_raw", ""), v[:80]))
            checks.append(check("REV-6", area, "Latest entry free of draft / placeholder values",
                                "FAIL" if hits else "PASS",
                                evidence=hits or ["Rev %s, %s" % (latest["rev_raw"],
                                                                  latest["date_raw"])],
                                note=("The document cannot be approved with these values in "
                                      "its revision history.") if hits else None))

        # Descriptions a reader could check.
        vague = [e for e in entries if e["description"] and VAGUE_DESC_RE.match(e["description"])]
        oldest = min(entries, key=lambda e: rev_key(e["rev"])) if entries else None
        problems = ["Rev %s: '%s' says nothing checkable" % (e["rev_raw"], e["description"])
                    for e in vague]
        if (oldest and len(entries) >= 1 and "description" in cols and oldest["description"]
                and not INITIAL_RE.search(oldest["description"])):
            problems.append("the first entry (Rev %s) does not say it is the initial release: "
                            "'%s'" % (oldest["rev_raw"], oldest["description"][:80]))
        checks.append(check("REV-7", area, "Descriptions specific; first entry is the initial release",
                            "REVIEW" if problems else "PASS",
                            evidence=problems or None))

        # Change-order reference on the latest entry.
        if "dcr" in cols:
            ok = latest and latest.get("dcr") and not DRAFT_RE.search(latest["dcr"])
            checks.append(check("REV-8", area, "Latest entry carries a change-order reference",
                                "PASS" if ok else "FAIL",
                                evidence=["%s: '%s'" % (cols["dcr"], latest.get("dcr") if latest
                                                        else "")]))
        else:
            checks.append(check("REV-8", area, "Latest entry carries a change-order reference",
                                "N/A", note="The table has no change-order column."))

        # Sections cited by the entries exist.
        stale, broken, by_eye = [], [], []
        titles = [(s.get("number"), normalise(s.get("title") or "")) for s in sections
                  if s.get("number") and len(squash(s.get("title") or "")) >= 10]

        def has_children(num):
            return any(x.startswith(num + ".") for x in section_numbers)

        for e in entries:
            desc = e["description"] or ""
            seen = set()
            for m in CITED_SECTION_RE.finditer(desc):
                n = m.group(1).rstrip(".")
                if n in seen or n in section_numbers or n + ".0" in section_numbers:
                    continue
                seen.add(n)
                if e is not latest:
                    stale.append("Rev %s cites section %s, which this revision does not have"
                                 % (e["rev_raw"], n))
                    continue
                # The sentence the citation sits in says what kind of claim it is.
                start = max(desc.rfind(". ", 0, m.start()), desc.rfind("; ", 0, m.start())) + 1
                ends = [x for x in (desc.find(". ", m.end()), desc.find("; ", m.end()))
                        if x != -1]
                sentence = desc[start:min(ends) if ends else len(desc)]
                parent = n.rsplit(".", 1)[0] if "." in n else None
                moved = [num for num, t in titles if squash(t) in squash(sentence)]
                if parent and parent in section_numbers and not has_children(parent):
                    by_eye.append(
                        "Rev %s cites %s: section %s exists but its numbered steps are not "
                        "headings - open section %s and confirm step %s is there"
                        % (e["rev_raw"], n, parent, parent, n))
                elif moved:
                    broken.append(
                        "Rev %s cites section %s, which this revision does not have; the "
                        "title it names is section %s here - the entry uses the previous "
                        "revision's numbering" % (e["rev_raw"], n, ", ".join(moved)))
                elif REMOVAL_RE.search(sentence):
                    by_eye.append(
                        "Rev %s says content was removed from section %s, which this revision "
                        "does not have - consistent with a removed or renumbered section; "
                        "confirm against the previous revision, and cite the old number as "
                        "\"former section %s\"" % (e["rev_raw"], n, n))
                else:
                    broken.append("Rev %s cites section %s, which this revision does not have"
                                  % (e["rev_raw"], n))
        if not section_numbers:
            res = "REVIEW"
        elif broken:
            res = "FAIL"
        elif stale or by_eye:
            res = "REVIEW"
        else:
            res = "PASS"
        note = None
        if broken:
            note = ("A reader must be able to find what the latest entry cites: use this "
                    "revision's section numbers.")
        elif stale and not by_eye:
            note = ("Older entries record the numbering of their time: a stale number there "
                    "is not wrong, only no longer navigable.")
        checks.append(check("REV-9", area, "Sections cited in the history exist", res,
                            evidence=(broken + by_eye + stale) or None, note=note,
                            latest_entry_broken=len(broken), latest_entry_by_eye=len(by_eye),
                            older_entries_stale=len(stale)))

        # Effective date not before the latest entry's date.
        eff_date = parse_date(eff)[0] if eff else None
        if eff_date and latest and latest["date"]:
            res = "FAIL" if eff_date.isoformat() < latest["date"] else "PASS"
            checks.append(check("REV-10", area, "Effective date not before the latest entry",
                                res, evidence=["effective %s; Rev %s dated %s"
                                               % (eff, latest["rev_raw"], latest["date_raw"])]))
        else:
            checks.append(check("REV-10", area, "Effective date not before the latest entry",
                                "N/A", note="No effective date and latest-entry date pair to "
                                            "compare."))

    # The claims of the latest entry, for the reviewer to find in the body.
    claims = []
    if latest and latest.get("description"):
        for part in re.split(r"(?<=[.;])\s+|\n|\s+-\s+|•", latest["description"]):
            p = normalise(part).strip(" ;.")
            if len(p) > 3:
                cited = [m.group(1) for m in CITED_SECTION_RE.finditer(p)]
                claims.append({"claim": p, "sections_cited": cited,
                               "sections_exist": all(
                                   c.rstrip(".") in section_numbers
                                   or c.rstrip(".") + ".0" in section_numbers
                                   for c in cited) if cited else None})

    summary = {}
    for c in checks:
        summary[c["result"]] = summary.get(c["result"], 0) + 1
    return {
        "format": fmt,
        "checks": checks,
        "summary": summary,
        "revision_history": rh and {k: v for k, v in rh.items()},
        "latest_entry_claims": claims,
        "file_name": fname,
        "header_revision": header_rev,
        "header_revision_confidence": rev_conf,
        "today": today.isoformat(),
    }
