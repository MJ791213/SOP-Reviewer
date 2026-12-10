#!/usr/bin/env python3
"""Candidates for contradictions inside one SOP.

Called by extract_sop.py; the result is written to extract.json under
"consistency". Everything here is a CANDIDATE for the reviewer to read, not a
finding: two sentences that share most of their words and give different
numbers may be a contradiction, or two different requirements. The scan's job
is to make sure the reviewer reads both sentences side by side.

  quantity_conflicts    similar sentences in two places giving different values
                        ("within 90 days" / "within 60 days"), or the same value
                        with a different qualifier (working / calendar days)
  approval_conflicts    two different roles approving, authorising or owning
                        what looks like the same thing
  edition_conflicts     the same standard cited with two different editions
  missing_sections      "see Section 7.3" where no section 7.3 exists
  missing_attachments   "Attachment 2", "Appendix B" with no such heading in the
                        file (it may be a separate controlled file: say so)
  cited_not_listed      a controlled document used in the body and absent from
                        the references section
  listed_not_cited      a document in the references section the body never uses
  defined_not_used      a term defined in the definitions section and never used
  roles_not_assigned    a role that acts in the procedure and is absent from the
                        responsibilities section
  quantities            every number-with-unit statement, for reading across
"""
import re

from docx_common import document_ids, normalise

STOPWORDS = set("""
a an and are as at be been being by for from has have if in into is it its of on or
shall should must may will can that the their then there these this those to was were
with within without not no any all each every such per than which who whom whose when
where while during after before until upon also other more most least than via under
over between above below about against up out off both either neither only same so
""".split())

TOKEN_RE = re.compile(r"[a-z][a-z0-9]+")
STEM = 6  # 5 makes "complaint" and "completed" the same word

SENT_SPLIT_RE = re.compile(r"(?<=[.;!?])\s+(?=[A-Z0-9(])|\n+")

TIME_UNITS = {
    "minute": 1 / 1440.0, "min": 1 / 1440.0, "hour": 1 / 24.0, "hr": 1 / 24.0,
    "day": 1.0, "week": 7.0, "month": 30.4, "year": 365.0, "yr": 365.0,
}
QUANTITY_RE = re.compile(
    r"(?<![\w.])(\d+(?:\.\d+)?)(?:\s*(?:-|–|to)\s*(\d+(?:\.\d+)?))?\s*\)?[\s\-‑]*"
    r"((?:calendar|working|business|work)[\s\-‑]+)?"
    r"(minutes?|mins?|hours?|hrs?|days?|weeks?|months?|years?|yrs?|%|percent|°\s?[CF])"
    r"(?![A-Za-z])", re.I)

APPROVE_RE = re.compile(r"\b(approv\w*|authori[sz]\w*|sign[- ]?off)\b", re.I)
ROLE_WORDS_RE = re.compile(
    r"\b((?:[A-Z][A-Za-z&]+\s+){0,3}(?:Manager|Director|Engineer|Specialist|Lead|Officer|"
    r"Representative|Head|Supervisor|Scientist|Coordinator|President|Committee|Board|"
    r"Department|Team|Function|Assurance|Affairs))\b")

SECTION_REF_RE = re.compile(r"(?:\b[Ss]ections?|§|\b[Cc]lause)\s*(\d+(?:\.\d+)+|\d+\.0|\d+)(?!\s*(?:of|CFR|\.\d))")
EXTERNAL_HINT_RE = re.compile(
    r"\b(ISO|IEC|CFR|IVDR|MDR|EN|Regulation|Directive|Annex|Article|Part|standard|"
    r"SOP|QSP|WI|procedure\s+[A-Z])", re.I)
ATTACH_REF_RE = re.compile(r"\b(Attachment|Appendix|Annex|Exhibit)\s+([A-Z]|\d{1,2})\b")

REFERENCE_HEAD_RE = re.compile(
    r"\breferences?\b|related (?:materials|documents|procedures)|associated documents|"
    r"applicable documents", re.I)
DEFINITION_HEAD_RE = re.compile(r"definition|acronym|abbreviation|glossary|terminology", re.I)
RESPONSIBILITY_HEAD_RE = re.compile(r"responsib|authorit|roles?\b", re.I)
HISTORY_HEAD_RE = re.compile(r"revision history|change history|document history|version history",
                             re.I)

EDITION_RE = re.compile(
    r"\b((?:ISO/IEC|ISO/TR|ISO/TS|ISO|IEC|EN ISO|EN)\s*(?:TR\s*|TS\s*)?\d{3,5}(?:-\d+)*)"
    r"\s*:\s*((?:19|20)\d{2})")


def stems(text, drop=()):
    out = set()
    for t in TOKEN_RE.findall((text or "").lower()):
        if t in STOPWORDS or len(t) < 3 or t in drop:
            continue
        out.add(t[:STEM])
    return out


def split_sentences(text):
    return [normalise(s) for s in SENT_SPLIT_RE.split(text or "") if normalise(s)]


def head(section):
    return section.get("title") or section.get("heading") or ""


def overlap(a, b):
    """Shared stems over the smaller set: 1.0 when one sentence contains the other."""
    if not a or not b:
        return 0.0, 0
    shared = len(a & b)
    return shared / float(min(len(a), len(b))), shared


# --------------------------------------------------------------------------
# Quantities
# --------------------------------------------------------------------------


def quantities(sections):
    out = []
    for s in sections:
        if HISTORY_HEAD_RE.search(head(s)):
            continue
        for sent in split_sentences(s.get("text")):
            for m in QUANTITY_RE.finditer(sent):
                unit = m.group(4).lower().rstrip("s").replace(" ", "")
                unit = {"percent": "%", "min": "minute", "hr": "hour", "yr": "year"}.get(unit, unit)
                low = float(m.group(1))
                high = float(m.group(2)) if m.group(2) else low
                if unit in TIME_UNITS:
                    kind = "time"
                    norm = (low * TIME_UNITS[unit], high * TIME_UNITS[unit])
                elif unit == "%":
                    kind, norm = "percent", (low, high)
                else:
                    kind, norm = "temperature-" + unit[-1].upper(), (low, high)
                context = QUANTITY_RE.sub(" ", sent)
                out.append({
                    "value": normalise(m.group(0)),
                    "kind": kind,
                    "qualifier": (m.group(3) or "").strip(" -‑").lower() or None,
                    "section": s["label"],
                    "sentence": sent[:300],
                    "_norm": norm,
                    "_stems": stems(context),
                })
    return out


def same_value(a, b):
    for x, y in zip(a, b):
        big = max(abs(x), abs(y))
        if big and abs(x - y) / big > 0.05:
            return False
    return True


def quantity_conflicts(qs):
    """Pairs of similar sentences whose values of the same kind do not overlap.

    A sentence that offers two values ("the 30-day or 5-working-day timeframe")
    is compared as a set: it conflicts with another sentence only when the two
    share no value at all.
    """
    groups = {}
    for q in qs:
        g = groups.setdefault((q["sentence"], q["kind"]), {
            "sentence": q["sentence"], "kind": q["kind"], "section": q["section"],
            "values": [], "norms": [], "qualifiers": set(), "_stems": q["_stems"]})
        g["values"].append(q["value"])
        g["norms"].append(q["_norm"])
        if q["qualifier"]:
            g["qualifiers"].add(q["qualifier"])
    rows = list(groups.values())
    out = []
    for i in range(len(rows)):
        for j in range(i + 1, len(rows)):
            a, b = rows[i], rows[j]
            if a["kind"] != b["kind"]:
                continue
            score, shared = overlap(a["_stems"], b["_stems"])
            small = min(len(a["_stems"]), len(b["_stems"]))
            # A short sentence has to be contained in the other one entirely.
            if shared < 2 or (small <= 3 and score < 1.0) or (small > 3 and (
                    score < 0.6 or shared < 3)):
                continue
            common = any(same_value(x, y) for x in a["norms"] for y in b["norms"])
            qual = (common and a["qualifiers"] and b["qualifiers"]
                    and a["qualifiers"] != b["qualifiers"]
                    and "calendar" in (a["qualifiers"] | b["qualifiers"]))
            if common and not qual:
                continue
            out.append({
                "why": ("same value, different day count (calendar / working)" if common
                        else "different values"),
                "a": {"value": " / ".join(a["values"]), "section": a["section"],
                      "sentence": a["sentence"]},
                "b": {"value": " / ".join(b["values"]), "section": b["section"],
                      "sentence": b["sentence"]},
                "similarity": round(score, 2),
            })
    out.sort(key=lambda r: -r["similarity"])
    return out[:25]


# --------------------------------------------------------------------------
# Who approves what
# --------------------------------------------------------------------------


def approval_conflicts(sections, known_roles):
    rows = []
    role_stems_all = set()
    for r in known_roles:
        role_stems_all |= stems(r)
    for s in sections:
        if HISTORY_HEAD_RE.search(head(s)):
            continue
        for sent in split_sentences(s.get("text")):
            if "|" in sent or not APPROVE_RE.search(sent):
                continue
            roles = {r for r in known_roles if r.lower() in sent.lower()}
            for m in ROLE_WORDS_RE.finditer(sent):
                cand = re.sub(r"^(?:The|A|An|Each|Any)\s+", "", normalise(m.group(1)))
                if len(cand.split()) >= 2:
                    roles.add(cand)
            # Drop a role that is only the tail of a longer one in the sentence.
            roles = {r for r in roles if not any(r != o and r.lower() in o.lower() for o in roles)}
            if not roles:
                continue
            drop = set()
            for r in roles:
                drop |= {t for t in TOKEN_RE.findall(r.lower())}
            obj = stems(APPROVE_RE.sub(" ", sent), drop=drop) - role_stems_all
            if len(obj) < 2:
                continue
            rows.append({"roles": sorted(roles), "section": s["label"], "sentence": sent[:300],
                         "_obj": obj})
    out, seen = [], set()
    for i in range(len(rows)):
        for j in range(i + 1, len(rows)):
            a, b = rows[i], rows[j]
            if set(a["roles"]) & set(b["roles"]) or a["sentence"] == b["sentence"]:
                continue
            score, shared = overlap(a["_obj"], b["_obj"])
            if score < 0.6 or shared < 2:
                continue
            key = tuple(sorted([a["sentence"], b["sentence"]]))
            if key in seen:
                continue
            seen.add(key)
            out.append({
                "a": {"roles": a["roles"], "section": a["section"], "sentence": a["sentence"]},
                "b": {"roles": b["roles"], "section": b["section"], "sentence": b["sentence"]},
                "similarity": round(score, 2),
            })
    out.sort(key=lambda r: -r["similarity"])
    return out[:15]


# --------------------------------------------------------------------------
# References that resolve to nothing
# --------------------------------------------------------------------------


def section_numbers(sections):
    nums = set()
    for s in sections:
        n = (s.get("number") or "").rstrip(".")
        if not n:
            continue
        nums.add(n)
        if n.endswith(".0"):
            nums.add(n[:-2])
        else:
            nums.add(n + ".0")
    # Numbered paragraphs inside a section ("5.2 Regulatory owns ...") count too.
    for s in sections:
        for line in (s.get("text") or "").splitlines():
            m = re.match(r"^\s*(\d+(?:\.\d+)+)\s+\S", line)
            if m:
                nums.add(m.group(1))
    return nums


def cross_references(sections):
    nums = section_numbers(sections)
    all_text = "\n".join((s.get("heading") or "") + "\n" + (s.get("text") or "") for s in sections)
    missing_sections, missing_attachments = [], []
    seen = set()
    for s in sections:
        if HISTORY_HEAD_RE.search(head(s)):
            continue  # the revision history is checked by doc_control.py
        for sent in split_sentences(s.get("text")):
            for m in SECTION_REF_RE.finditer(sent):
                n = m.group(1).rstrip(".")
                # "section 7.3 of ISO 13485" is a clause of something else.
                around = sent[max(0, m.start() - 40):m.end() + 40]
                if EXTERNAL_HINT_RE.search(around.replace(m.group(0), " ")):
                    continue
                if n in nums or (n, s["label"]) in seen:
                    continue
                seen.add((n, s["label"]))
                missing_sections.append({"reference": normalise(m.group(0)),
                                         "section": s["label"], "sentence": sent[:300]})
            for m in ATTACH_REF_RE.finditer(sent):
                label = "%s %s" % (m.group(1), m.group(2))
                if m.group(1) == "Annex" and EXTERNAL_HINT_RE.search(
                        sent[max(0, m.start() - 60):m.start()]):
                    continue
                heading_rx = re.compile(r"(?m)^\s*%s\s+%s\b" % (m.group(1), re.escape(m.group(2))))
                if heading_rx.search(all_text) or label in seen:
                    continue
                seen.add(label)
                missing_attachments.append({"reference": label, "section": s["label"],
                                            "sentence": sent[:300]})
    return missing_sections, missing_attachments


def referenced_documents(sections, own_ids):
    listed, cited = {}, {}
    has_reference_section = False
    for s in sections:
        h = head(s)
        if HISTORY_HEAD_RE.search(h):
            continue
        is_ref = bool(REFERENCE_HEAD_RE.search(h))
        has_reference_section = has_reference_section or is_ref
        for doc_id in document_ids(s.get("text")):
            if doc_id in own_ids:
                continue
            (listed if is_ref else cited).setdefault(doc_id, s["label"])
    if not has_reference_section:
        return [], [], False
    cited_not_listed = [{"document": d, "first_used_in": sec}
                        for d, sec in cited.items() if d not in listed]
    listed_not_cited = [{"document": d, "listed_in": sec}
                        for d, sec in listed.items() if d not in cited]
    return cited_not_listed, listed_not_cited, True


# --------------------------------------------------------------------------
# Definitions and roles
# --------------------------------------------------------------------------


def defined_terms(sections):
    terms = []
    for s in sections:
        if not DEFINITION_HEAD_RE.search(head(s)):
            continue
        for line in (s.get("text") or "").splitlines():
            line = normalise(line)
            m = re.match(r"^([A-Z][A-Za-z0-9/&\- ]{1,48}?)\s*(?:[:—–]| - |\|)\s*\S", line)
            if m:
                term = m.group(1).strip()
                if 1 <= len(term.split()) <= 5 and term.lower() not in ("term", "definition",
                                                                        "acronym", "note"):
                    terms.append((term, s["label"]))
    return terms


def definitions(sections):
    terms = defined_terms(sections)
    if not terms:
        return []
    body = "\n".join((s.get("text") or "") for s in sections
                     if not DEFINITION_HEAD_RE.search(head(s))
                     and not HISTORY_HEAD_RE.search(head(s))).lower()
    out = []
    for term, where in terms:
        t = term.lower()
        variants = {t, t.rstrip("s"), t + "s"}
        if t.endswith("y"):
            variants.add(t[:-1] + "ies")
        if not any(re.search(r"\b%s\b" % re.escape(v), body) for v in variants if v):
            out.append({"term": term, "defined_in": where})
    return out


def roles_not_assigned(sections, known_roles):
    resp = [s for s in sections if RESPONSIBILITY_HEAD_RE.search(head(s))]
    if not resp or not known_roles:
        return []
    resp_text = "\n".join(s.get("text") or "" for s in resp).lower()
    out = []
    for role in sorted(set(known_roles)):
        if role.lower() in resp_text:
            continue
        where = next((s["label"] for s in sections
                      if s not in resp and not HISTORY_HEAD_RE.search(head(s))
                      and role.lower() in (s.get("text") or "").lower()), None)
        if where:
            out.append({"role": role, "first_used_in": where})
    return out


def edition_conflicts(sections):
    seen = {}
    for s in sections:
        for m in EDITION_RE.finditer(s.get("text") or ""):
            name = normalise(m.group(1)).upper().replace("EN ISO", "ISO")
            seen.setdefault(name, {}).setdefault(m.group(2), s["label"])
    return [{"standard": name, "editions": [{"edition": e, "section": sec}
                                            for e, sec in sorted(eds.items())]}
            for name, eds in sorted(seen.items()) if len(eds) > 1]


# --------------------------------------------------------------------------


def scan(extract, own_ids=()):
    sections = extract["sections"]
    known_roles = [r["value"] for r in extract.get("roles") or []]
    qs = quantities(sections)
    missing_sections, missing_attachments = cross_references(sections)
    cited_not_listed, listed_not_cited, has_refs = referenced_documents(sections, set(own_ids))
    result = {
        "quantity_conflicts": quantity_conflicts(qs),
        "approval_conflicts": approval_conflicts(sections, known_roles),
        "edition_conflicts": edition_conflicts(sections),
        "missing_sections": missing_sections,
        "missing_attachments": missing_attachments,
        "cited_not_listed": cited_not_listed,
        "listed_not_cited": listed_not_cited,
        "has_reference_section": has_refs,
        "defined_not_used": definitions(sections),
        "roles_not_assigned": roles_not_assigned(sections, known_roles),
        "quantities": [{k: v for k, v in q.items() if not k.startswith("_")} for q in qs],
        "note": ("Candidates only. Read both sentences before reporting any of these; two "
                 "similar sentences with different numbers can be two different requirements."),
    }
    result["summary"] = {k: len(result[k]) for k in (
        "quantity_conflicts", "approval_conflicts", "edition_conflicts", "missing_sections",
        "missing_attachments", "cited_not_listed", "listed_not_cited", "defined_not_used",
        "roles_not_assigned")}
    return result
