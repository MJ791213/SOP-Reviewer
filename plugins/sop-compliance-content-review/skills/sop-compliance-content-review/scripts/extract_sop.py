#!/usr/bin/env python3
"""Read an SOP and write everything the review needs as extract.json.

Usage:
    python3 extract_sop.py <file.docx|file.pdf|file.md> --out <dir> [--today YYYY-MM-DD]

What it produces, and why each part is there:

  document         doc id, title, revision, effective date, from the page
                   header and the body - the header is where identification
                   defects hide, and `document.paragraphs` never reaches it.
  sections         the numbered section tree, with the heading numbers Word
                   displays rebuilt from numbering.xml (most controlled
                   templates keep them out of the text entirely).
  document_control file name, header, footer and revision history checks
                   (doc_control.py, QA review only): PASS / FAIL / REVIEW / N/A
                   per check, with the evidence, plus the claims of the latest
                   revision entry for the reviewer to find in the body.
  consistency      candidates for contradictions inside the SOP (consistency.py):
                   the same quantity stated two ways, two roles approving the
                   same thing, references that resolve to nothing, documents
                   cited but not listed, terms defined and never used.
  canonical_parts  which of the standard SOP parts (purpose, scope,
                   responsibilities, definitions, procedure, records,
                   references, revision history, training) were found, and in
                   which section.
  normative        the shall/must/should/may counts and every normative
                   sentence with its section, so a requirement written as
                   "should" can be found.
  vague_terms      undefined qualifiers ("as appropriate", "timely",
                   "periodically") with the sentence they sit in. Each one is a
                   candidate finding, not a finding: the reviewer decides
                   whether it governs a decision.
  citations        every standard, regulation and guidance cited, with the
                   edition if one was given and the section it appears in.
  internal_refs    referenced controlled documents and forms.
  roles            the role names the SOP uses.
  retention        any sentence that states a retention period.
  placeholders     TBD / XXX / draft markup left in.
  topic_signals    keyword scores per SOP type from assets/sop-type-map.json,
                   ranked. This is a SUGGESTION for classification, never the
                   answer; the reviewer confirms the subject.

Nothing is written back to the source document. The source is opened
read-only.
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from docx_common import (  # noqa: E402
    DOC_ID_RE,
    HEADING_NUM_RE,
    REV_RE,
    HeadingNumberer,
    cell_text,
    document_ids,
    heading_level,
    iter_block_items,
    normalise,
    para_text,
    table_text_rows,
    text_of,
)

from docx.oxml.ns import qn  # noqa: E402

import consistency  # noqa: E402

# doc_control.py ships with the QA review only. Without it, the header, footer
# and revision history checks are simply not run.
try:
    import doc_control  # noqa: E402
except ImportError:  # pragma: no cover - depends on which plugin this is
    doc_control = None

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TYPE_MAP = os.path.join(SKILL_DIR, "assets", "sop-type-map.json")

# --------------------------------------------------------------------------
# Patterns
# --------------------------------------------------------------------------

#: The canonical parts of an SOP, by the headings they are written under.
CANONICAL_PARTS = [
    ("purpose", r"\b(purpose|objective|aim)\b"),
    ("scope", r"\bscope|applicab(le|ility)\b"),
    ("responsibilities", r"\bresponsib|roles?\b|accountab"),
    ("definitions", r"\bdefinition|terminolog|abbreviation|acronym|glossar"),
    ("references", r"\breference|related document|applicable document|associated document"),
    ("procedure", r"\bprocedure|process|instruction|method|workflow|activit(y|ies)\b"),
    ("records", r"\brecord|documentation retained|retention"),
    ("forms", r"\bform|template|attachment|appendi|exhibit|annex"),
    ("training", r"\btraining|competenc|qualification of personnel"),
    ("revision_history", r"\brevision history|change history|document history|version history"),
    ("safety", r"\bsafety|precaution|ppe|hazard|ehs"),
    ("equipment_materials", r"\bequipment|material|reagent|supplies|tools"),
]

NORMATIVE_RE = re.compile(r"\b(shall|must|should|may|will|is required to|are required to)\b", re.I)

VAGUE_TERMS = [
    "as appropriate", "as necessary", "as needed", "as applicable", "if applicable",
    "where applicable", "where appropriate", "where necessary", "where required",
    "if required", "if deemed", "at the discretion", "timely", "promptly",
    "periodically", "regularly", "routinely", "adequate", "adequately",
    "sufficient", "sufficiently", "significant", "representative",
    "reasonable", "as soon as possible", "when feasible", "best practice",
    "good practice", "may be", "generally", "normally", "typically",
]

CITATION_PATTERNS = [
    # ISO / IEC / EN / national adoptions, with optional part and edition.
    (
        "standard",
        re.compile(
            r"\b(?:(?:ANSI|AAMI|EN|BS|DIN|JIS|ASTM|UL)[\s/]+)*"
            r"(?:ISO/IEC|ISO/TR|ISO/TS|IEC/TR|ISO|IEC|ASTM|AAMI|UL)"
            r"\s*(?:TR|TS)?\s*(\d{3,5}(?:[-‑]\d+)*)"
            r"(?:\s*[:\-]\s*(\d{4}))?"
            r"(?:\s*(?:/|\+)\s*(?:AMD|A|Amd|AC)\s*\d*(?:\s*[:\-]\s*\d{4})?)?",
            re.I,
        ),
    ),
    # US Code of Federal Regulations.
    ("us_cfr", re.compile(r"\b(\d{1,2})\s*CFR\s*(?:Part\s*)?(\d+(?:\.\d+)?)", re.I)),
    # EU regulations and directives.
    (
        "eu_legislation",
        re.compile(
            r"\b(?:Regulation|Directive)\s*\(?(?:EU|EC|EEC)\)?\s*(?:No\.?\s*)?(\d{4}/\d{2,4})",
            re.I,
        ),
    ),
    ("eu_shorthand", re.compile(r"\b(IVDR|MDR|IVDD|MDD|AIMDD)\b")),
    ("ich", re.compile(r"\bICH\s*([A-Z]\s?\d+[A-Z]?(?:\s*\(\s*R\d+\s*\))?)", re.I)),
    ("imdrf", re.compile(r"\b(IMDRF|GHTF|MDCG|MDSAP)\b[/\s:-]*([A-Za-z0-9/\.\-]{0,24}"
                         r"(?:\s+WG\s?/\s?N\d+[A-Za-z0-9]*)?(?:\s*FINAL)?(?:\s?:\s?\d{4})?)")),
    ("standard_en", re.compile(r"\bEN\s+(\d{3,5}(?:[-‑]\d+)*)(?:\s*[:\-]\s*(\d{4}))?")),
    ("clsi", re.compile(r"\b(?:CLSI\s*)?((?:EP|GP|MM|AUTO|POCT|QMS|C|H|M)\d{1,3}(?:-A\d?|-Ed\d)?)\b")),
    ("fda_guidance", re.compile(r"\b(510\(k\)|PMA|De Novo|QSIT|QMSR|QSR)\b")),
    ("other_standard", re.compile(r"\b(USP|Ph\.?\s?Eur\.?|WHO\s+TRS|OECD\s+GLP)\b")),
]

PLACEHOLDER_RE = re.compile(
    r"(\bTBD\b|\bTBC\b|\bXXX+\b|\bTO BE (?:DETERMINED|DEFINED|CONFIRMED|ADDED)\b|"
    r"\bINSERT\s+(?:TEXT|DATE|NAME|HERE)\b|\bPLACEHOLDER\b|\bLOREM IPSUM\b|"
    r"\[\s*\?+\s*\]|\?\?\?+|<<[^>]{0,40}>>|\bDRAFT\b|"
    # Template and generator markers: "[NEEDS INFORMATION: ...]", "[INSERT ...]",
    # "Pending verification", "Pending approval", "Pending assignment".
    # Matched on the opening marker alone: a generator's question inside the
    # brackets often ends in "?", which splits the sentence before the "]".
    r"\[\s*(?:NEEDS?|INSERT|ADD|CONFIRM|VERIFY|TODO|FIXME)\b[^\]\n]{0,80}|"
    r"\bPending\s+(?:verification|approval|assignment|confirmation|review|input)\b|"
    r"\bTODO\b|\bFIXME\b)",
    re.I,
)

RETENTION_RE = re.compile(
    r"(?:retain|retention|archiv|keep|kept|stor(?:e|ed|age))[^.]{0,140}?"
    r"(\d+\s*(?:year|yr|month)s?|TBD\s*(?:year|month)s?|TBC\s*(?:year|month)s?|"
    r"XXX+\s*(?:year|month)s?|lifetime of the device|life of the device|"
    r"indefinite(?:ly)?|permanent(?:ly)?|TBD|TBC)",
    re.I,
)

ROLE_RE = re.compile(
    r"\b((?:Quality|Regulatory|Document|Design|Manufacturing|Production|Process|Project|Product|"
    r"Laboratory|Lab|Clinical|Software|Test|Validation|Supplier|Materials|Service|Training|Safety|"
    r"Risk|Technical|Operations|R&D|QA|QC|RA)\s+"
    r"(?:Assurance\s+|Control\s+|Affairs\s+|Management\s+)?"
    r"(?:Manager|Director|Engineer|Specialist|Lead|Associate|Technician|Analyst|Owner|Representative|"
    r"Head|Supervisor|Scientist|Coordinator|Reviewer|Approver))\b"
    r"|\b(Management Representative|Top Management|Process Owner|Document Owner|Author|Approver|Reviewer|"
    r"Subject Matter Expert|SME|Designee|Department Head|PRRC|Person Responsible for Regulatory Compliance)\b"
)

FORM_RE = re.compile(r"\b((?:FRM|FM|F|TMP|TEMP|CHK|LOG|WI|SOP|QSP|POL|REC|QF)[-\s]?\d{2,6}(?:-\d+)?)\b")

SENTENCE_SPLIT_RE = re.compile(r"(?<=[.;:!?])\s+(?=[A-Z0-9(])")


def sentences(text):
    out = []
    for raw in SENTENCE_SPLIT_RE.split(text or ""):
        s = raw.strip()
        if s:
            out.append(s)
    return out or ([text.strip()] if (text or "").strip() else [])


# --------------------------------------------------------------------------
# .docx
# --------------------------------------------------------------------------


def etree_xml(element):
    from lxml import etree
    return etree.tostring(element, encoding="unicode")


def custom_properties(path):
    """Custom document properties (docProps/custom.xml), as an eQMS stamps them:
    Qualtrax writes ##TITLE##, ##NUMBER##, ##REVISION##, ##STATUS## ..."""
    import zipfile
    try:
        with zipfile.ZipFile(path) as z:
            xml = z.read("docProps/custom.xml").decode("utf-8", "replace")
    except Exception:
        return {}
    props = {}
    for m in re.finditer(r'<property\b[^>]*\bname="([^"]+)"[^>]*>\s*<vt:\w+>(.*?)</vt:\w+>',
                         xml, re.S):
        value = re.sub(r"\s+", " ", m.group(2)).strip()
        value = (value.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
                 .replace("&quot;", '"').replace("&apos;", "'"))
        props[m.group(1)] = value
    return props


def collect_headers_footers(document):
    headers, footers = [], []
    for i, sec in enumerate(document.sections):
        for kind, part, bucket in (
            ("default", sec.header, headers),
            ("first_page", sec.first_page_header, headers),
            ("even_page", sec.even_page_header, headers),
            ("default", sec.footer, footers),
            ("first_page", sec.first_page_footer, footers),
            ("even_page", sec.even_page_footer, footers),
        ):
            try:
                if part.is_linked_to_previous and i > 0:
                    continue
                t = text_of(part)
                xml = part._element.xml
            except Exception:
                continue
            fields = sorted(set(re.findall(r"\b(PAGE|NUMPAGES|SECTIONPAGES)\b", xml)))
            # Fields that pull their text from a document property: the header
            # shows the cached value until the fields are next updated.
            property_fields = sorted(set(
                m.strip() for m in re.findall(r"DOCPROPERTY\s+\"?([^\\\"<]+?)\"?\s*(?:\\|<)", xml)))
            # Cells whose text comes from a page field: their digits are page
            # numbers, never a revision.
            page_field_cells = []
            try:
                for tc in part._element.iter(qn("w:tc")):
                    if re.search(r"\b(PAGE|NUMPAGES|SECTIONPAGES)\b", etree_xml(tc)):
                        page_field_cells.append(normalise(cell_text(tc)))
            except Exception:
                pass
            if t.strip() or fields:
                bucket.append(
                    {"section": i, "type": kind, "text": t, "has_page_fields": bool(fields),
                     "fields": fields, "page_field_cells": page_field_cells,
                     "property_fields": property_fields}
                )
    return headers, footers


def build_sections_docx(document):
    numberer = HeadingNumberer(document)
    number_source = numberer.source
    allow_text_headings = number_source != "resolved"
    sections = []
    title_paragraph = None
    current = {"number": None, "heading": "(front matter)", "level": 0,
               "paragraphs": [], "tables": []}
    for block in iter_block_items(document):
        if block.__class__.__name__ == "Paragraph":
            text = normalise(para_text(block))
            if not text:
                continue
            lvl = heading_level(block, allow_text_fallback=allow_text_headings)
            if lvl == 0:
                if title_paragraph is None:
                    title_paragraph = text
                current["paragraphs"].append(text)
                continue
            if lvl is not None:
                sections.append(current)
                m = HEADING_NUM_RE.match(text)
                if m:
                    number, title, src = m.group(1), m.group(2), "text"
                else:
                    number = numberer.number_for(block, lvl)
                    title, src = text, (number_source if number else None)
                current = {"number": number, "heading": text, "title": title,
                           "number_source": src, "level": lvl,
                           "paragraphs": [], "tables": []}
                continue
            current["paragraphs"].append(text)
        else:
            current["tables"].append(table_text_rows(block))
    sections.append(current)
    for s in sections:
        s.setdefault("title", s["heading"])
        s.setdefault("number_source", None)
    return sections, title_paragraph, number_source


def read_docx(path):
    from docx import Document

    document = Document(path)
    headers, footers = collect_headers_footers(document)
    sections, title_paragraph, number_source = build_sections_docx(document)
    core_title = None
    try:
        core_title = normalise(document.core_properties.title) or None
    except Exception:
        pass
    return {
        "format": "docx",
        "headers": headers,
        "footers": footers,
        "sections": sections,
        "title_paragraph": title_paragraph,
        "core_title": core_title,
        "custom_properties": custom_properties(path),
        "heading_number_source": number_source,
    }


# --------------------------------------------------------------------------
# .pdf
# --------------------------------------------------------------------------


def running_lines(pages, band=3):
    """Lines repeated at the top or bottom of most pages: header/footer text."""
    if len(pages) < 2:
        return [], []
    tops, bottoms = {}, {}
    for text in pages:
        lines = [ln.strip() for ln in (text or "").splitlines() if ln.strip()]
        for ln in lines[:band]:
            tops[ln] = tops.get(ln, 0) + 1
        for ln in lines[-band:]:
            bottoms[ln] = bottoms.get(ln, 0) + 1
    threshold = max(2, int(len(pages) * 0.6))
    mask = re.compile(r"\d+")
    head = [ln for ln, n in tops.items() if n >= threshold]
    foot = [ln for ln, n in bottoms.items() if n >= threshold]
    # Also catch header lines that differ only in a page number.
    def families(bucket):
        fam = {}
        for ln, n in bucket.items():
            key = mask.sub("#", ln)
            fam.setdefault(key, []).append((ln, n))
        return [v[0][0] for k, v in fam.items() if sum(n for _, n in v) >= threshold]
    head = sorted(set(head) | set(families(tops)))
    foot = sorted(set(foot) | set(families(bottoms)))
    return head, foot


def read_pdf(path):
    try:
        import pdfplumber
    except ImportError:
        sys.exit("pdfplumber is required to read a PDF: pip install pdfplumber")
    pages = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            pages.append(page.extract_text() or "")
    if not any(p.strip() for p in pages):
        return {
            "format": "pdf",
            "headers": [],
            "footers": [],
            "sections": [],
            "title_paragraph": None,
            "core_title": None,
            "heading_number_source": "none",
            "fatal": "This PDF has no text layer; it is a scan. The SOP could not be read. "
                     "Ask for the .docx, or a PDF with text.",
        }
    head, foot = running_lines(pages)
    running = set(head) | set(foot)
    page_numbers_seen = 0
    sections = []
    current = {"number": None, "heading": "(front matter)", "title": "(front matter)",
               "level": 0, "number_source": "pdf-text", "paragraphs": [], "tables": []}
    title_paragraph = None
    for text in pages:
        for raw in (text or "").splitlines():
            line = normalise(raw)
            if not line or line in running:
                continue
            if re.fullmatch(r"(?:Page\s*)?\d+(\s*(?:of|/)\s*\d+)?", line, re.I):
                if re.search(r"of|/", line, re.I):
                    page_numbers_seen += 1
                continue
            m = HEADING_NUM_RE.match(line)
            is_heading = bool(m) and len(line) < 120 and not re.match(
                r"^\d{1,2}\s*CFR\b", line, re.I)
            if is_heading:
                sections.append(current)
                current = {"number": m.group(1), "heading": line, "title": m.group(2),
                           "level": m.group(1).count(".") + 1,
                           "number_source": "pdf-text", "paragraphs": [], "tables": []}
                continue
            if title_paragraph is None and len(line) < 120 and line.isupper():
                title_paragraph = line
            current["paragraphs"].append(line)
    sections.append(current)
    return {
        "format": "pdf",
        "headers": [{"section": 0, "type": "running", "text": "\n".join(head),
                     "has_page_fields": False}] if head else [],
        "footers": [{"section": 0, "type": "running", "text": "\n".join(foot),
                     "has_page_fields": False}] if foot else [],
        "sections": sections,
        "title_paragraph": title_paragraph,
        "core_title": None,
        "heading_number_source": "pdf-text",
        "page_numbers_seen": page_numbers_seen,
    }


# --------------------------------------------------------------------------
# .md / .txt
# --------------------------------------------------------------------------

MD_HEADING_RE = re.compile(r"^(#{1,6})\s+(.*\S)\s*$")
MD_TABLE_ROW_RE = re.compile(r"^\s*\|(.+)\|\s*$")
MD_TABLE_RULE_RE = re.compile(r"^\s*\|[\s:\-\|]+\|\s*$")


def strip_md(text):
    """Drop the markup that would otherwise end up quoted in a finding."""
    t = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    t = re.sub(r"(?<!\w)[*_](\S.*?\S)[*_](?!\w)", r"\1", t)
    t = re.sub(r"`([^`]+)`", r"\1", t)
    t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", t)
    t = re.sub(r"^\s*[-*+]\s+", "", t)
    t = re.sub(r"^\s*>\s?", "", t)
    return normalise(t)


def read_markdown(path):
    """An SOP pasted or exported as markdown or plain text.

    No page header exists in such a file, so document identification has to
    come from the body and from the file name, and the review has to say so:
    a markdown export cannot evidence what the controlled document's header
    says. Markdown tables are read as tables, so a responsibility matrix or a
    records table is not flattened into prose.
    """
    lines = open(path, encoding="utf-8", errors="replace").read().splitlines()
    sections = []
    current = {"number": None, "heading": "(front matter)", "title": "(front matter)",
               "level": 0, "number_source": "markdown", "paragraphs": [], "tables": []}
    title_paragraph = None
    pending_table = []

    def flush_table():
        if len(pending_table) >= 1:
            current["tables"].append([list(r) for r in pending_table])
        del pending_table[:]

    for raw in lines:
        line = raw.rstrip()
        if MD_TABLE_RULE_RE.match(line):
            continue
        m_tbl = MD_TABLE_ROW_RE.match(line)
        if m_tbl:
            cells = [strip_md(c) for c in m_tbl.group(1).split("|")]
            pending_table.append(cells)
            continue
        if pending_table:
            flush_table()
        m = MD_HEADING_RE.match(line)
        if m:
            hashes, text = m.group(1), strip_md(m.group(2))
            sections.append(current)
            num = HEADING_NUM_RE.match(text)
            if num:
                number, inner = num.group(1), num.group(2)
            else:
                number, inner = None, text
            level = len(hashes)
            if level == 1 and number is None and title_paragraph is None:
                title_paragraph = inner
            current = {"number": number, "heading": text, "title": inner,
                       "level": level, "number_source": "markdown" if number else None,
                       "paragraphs": [], "tables": []}
            continue
        text = strip_md(line)
        if text:
            current["paragraphs"].append(text)
    if pending_table:
        flush_table()
    sections.append(current)

    # The file name often carries the only document id a markdown export has.
    stem = re.sub(r"^[0-9a-f]{8}-(?=\S)", "", os.path.splitext(os.path.basename(path))[0])
    return {
        "format": "markdown",
        "headers": [],
        "footers": [],
        "sections": sections,
        "title_paragraph": title_paragraph,
        "core_title": None,
        "heading_number_source": "markdown",
        "filename_hint": stem,
    }


# --------------------------------------------------------------------------
# Analysis
# --------------------------------------------------------------------------


def section_label(s):
    if s.get("number"):
        return "%s %s" % (s["number"], s.get("title") or "")
    return s.get("heading") or "(unnamed section)"


def section_text(s):
    parts = list(s.get("paragraphs") or [])
    for tbl in s.get("tables") or []:
        for row in tbl:
            parts.append(" | ".join(c for c in row if c))
    return "\n".join(parts)


def identify_document(raw):
    """Doc id, title, revision and effective date, preferring the page header."""
    header_text = "\n".join(h["text"] for h in raw["headers"])
    footer_text = "\n".join(f["text"] for f in raw["footers"])
    # "Template FRM-0001 Rev 5" in a footer is the template's revision.
    footer_doc_text = (doc_control.strip_template(footer_text) if doc_control
                       else footer_text)
    front = ""
    for s in raw["sections"][:2]:
        front += "\n" + section_text(s)

    doc_ids, seen = [], set()
    hint = raw.get("filename_hint")
    sources = [(header_text, "header"), (front, "body"), (footer_doc_text, "footer")]
    if hint:
        # "SOP-0099_MDR_Reporting": the underscore is a word character, so the
        # id's closing word boundary is never found unless it is split off.
        sources.append((re.sub(r"[_.]+", " ", hint), "file name"))
    for blob, where in sources:
        for key in document_ids(blob):
            if key not in seen:
                seen.add(key)
                doc_ids.append({"id": key, "found_in": where})

    revision, rev_conf, rev_where = None, "not found", None
    for blob, where in ((header_text, "header"), (footer_doc_text, "footer"), (front, "body")):
        m = REV_RE.search(blob or "")
        if m:
            revision, rev_conf, rev_where = m.group(1), "labelled", where
            break
    if revision is None:
        # A header table cell holding a bare number is the usual template.
        for h in raw["headers"]:
            page_cells = {normalise(c) for c in h.get("page_field_cells") or []}
            for cell in re.split(r"[|\n]", h["text"] or ""):
                cell = cell.strip()
                if cell in page_cells:
                    continue
                if re.fullmatch(r"\d{1,2}(?:\.\d{1,2})?|[A-Z]", cell):
                    revision, rev_conf, rev_where = cell, "uncorroborated", "header"
                    break
            if revision:
                break

    eff_date = None
    m = re.search(
        r"(?:effective|issue[d]?|release[d]?|approval)\s*(?:date)?\s*[:\-]?\s*"
        r"([0-3]?\d[-/\s](?:[0-1]?\d|[A-Za-z]{3,9})[-/\s](?:19|20)\d{2}"
        r"|(?:19|20)\d{2}[-/][0-1]?\d[-/][0-3]?\d"
        r"|[A-Za-z]{3,9}\s+[0-3]?\d,?\s+(?:19|20)\d{2})",
        (header_text or "") + "\n" + (front or "") + "\n" + (footer_text or ""),
        re.I,
    )
    if m:
        eff_date = m.group(1).strip()

    title = raw.get("title_paragraph") or raw.get("core_title")
    header_title = None
    if header_text:
        cands = [c.strip() for c in re.split(r"[|\n]", header_text) if len(c.strip()) > 8]
        cands = [c for c in cands
                 if not DOC_ID_RE.fullmatch(c.strip())
                 and not REV_RE.fullmatch(c.strip())
                 and not re.fullmatch(r"(?:Page\s*)?\d+(\s*of\s*\d+)?", c.strip(), re.I)]
        if cands:
            header_title = max(cands, key=len)
            # "WI-7.4.3-01 - VERIFICATION OF PURCHASED PRODUCT": the id leads the title.
            stripped = re.sub(r"^\s*[\-–:|]\s*", "",
                              DOC_ID_RE.sub("", header_title, count=1)).strip()
            if stripped and DOC_ID_RE.match(header_title.strip()):
                header_title = stripped

    return {
        "doc_ids": doc_ids,
        "doc_id": doc_ids[0]["id"] if doc_ids else None,
        "title": title,
        "header_title": header_title,
        "revision": revision,
        "revision_confidence": rev_conf,
        "revision_found_in": rev_where,
        "effective_date": eff_date,
        "header_text": header_text,
        "footer_text": footer_text,
    }


def find_canonical_parts(sections):
    found = {}
    for key, pattern in CANONICAL_PARTS:
        rx = re.compile(pattern, re.I)
        hits = [section_label(s) for s in sections
                if s.get("title") and rx.search(s["title"])]
        found[key] = {"found": bool(hits), "sections": hits}
    return found


def harvest_normative(sections):
    counts = {"shall": 0, "must": 0, "should": 0, "may": 0, "will": 0}
    statements = []
    for s in sections:
        for sent in sentences(section_text(s)):
            for m in NORMATIVE_RE.finditer(sent):
                word = m.group(1).lower()
                # "may have caused or contributed" is the reporting threshold
                # in 21 CFR 803 and the IVDR, not a permission. Counting it as
                # "may" would make every vigilance SOP look permissive.
                if word == "may" and re.match(r"\s+(?:have|not\s+have)\b",
                                              sent[m.end():], re.I):
                    continue
                if word.startswith("is required") or word.startswith("are required"):
                    word = "must"
                counts[word] = counts.get(word, 0) + 1
            if NORMATIVE_RE.search(sent):
                statements.append({"section": section_label(s), "text": sent[:400]})
    return {"counts": counts, "statements": statements}


def harvest_vague(sections):
    out = []
    for s in sections:
        for sent in sentences(section_text(s)):
            low = sent.lower()
            for term in VAGUE_TERMS:
                if term in low:
                    out.append({"term": term, "section": section_label(s),
                                "sentence": sent[:300]})
    return out


def harvest_citations(sections):
    out, seen = [], set()
    for s in sections:
        label = section_label(s)
        text = section_text(s)
        for kind, rx in CITATION_PATTERNS:
            for m in rx.finditer(text):
                cite = normalise(m.group(0))
                if len(cite) < 4:
                    continue
                edition = None
                em = re.search(r"[:\-]\s*((?:19|20)\d{2})", cite)
                if em:
                    edition = em.group(1)
                key = (cite.lower(), label)
                if key in seen:
                    continue
                seen.add(key)
                out.append({"citation": cite, "kind": kind, "edition": edition,
                            "section": label})
    return out


def harvest_simple(sections, rx, fields):
    out, seen = [], set()
    for s in sections:
        label = section_label(s)
        for sent in sentences(section_text(s)):
            for m in rx.finditer(sent):
                value = normalise(next((g for g in m.groups() if g), m.group(0)))
                key = (value.lower(), label)
                if key in seen:
                    continue
                seen.add(key)
                row = {"value": value, "section": label}
                if "sentence" in fields:
                    row["sentence"] = sent[:300]
                out.append(row)
    return out


def score_topics(sections, type_map):
    blob = "\n".join(section_text(s) for s in sections).lower()
    titles = " ".join((s.get("title") or "") for s in sections).lower()
    signals = []
    for t in type_map["types"]:
        matched, score = [], 0.0
        for kw in t["keywords"]:
            k = kw.lower()
            n = blob.count(k)
            if n:
                weight = 1.0 + min(n, 5) * 0.2
                if k in titles:
                    weight += 2.0
                score += weight
                matched.append({"keyword": kw, "count": n, "in_heading": k in titles})
        if matched:
            signals.append({"type_id": t["id"], "name": t["name"],
                            "score": round(score, 2),
                            "matched_keywords": sorted(
                                matched, key=lambda m: -m["count"])[:12],
                            "matched_count": len(matched)})
    signals.sort(key=lambda s: -s["score"])
    return signals


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("document")
    ap.add_argument("--out", required=True, help="directory for extract.json")
    ap.add_argument("--today", help="YYYY-MM-DD to judge 'dated in the future' against "
                                    "(default: today)")
    ap.add_argument("--name", help="the file's real name, when the upload was renamed "
                                   "(the file name is checked against the header)")
    ap.add_argument("--strict-template", action="store_true",
                    help="the template requires a controlled-copy statement and a "
                         "template id in the footer: their absence is a FAIL, not a REVIEW")
    ap.add_argument("--no-conventions", action="store_true",
                    help="judge the document without the company conventions file "
                         "(assets/pillar-conventions.json): for a document on another "
                         "company's template")
    args = ap.parse_args()
    today = None
    if args.today:
        import datetime
        today = datetime.date.fromisoformat(args.today)

    path = args.document
    if not os.path.isfile(path):
        sys.exit("not a file: %s" % path)
    ext = os.path.splitext(path)[1].lower()
    if ext == ".docx":
        raw = read_docx(path)
    elif ext == ".pdf":
        raw = read_pdf(path)
    elif ext in (".md", ".markdown", ".txt"):
        raw = read_markdown(path)
    else:
        sys.exit("unsupported file type %r - give a .docx, a .pdf or a .md" % ext)

    warnings = []
    if raw.get("fatal"):
        warnings.append(raw["fatal"])

    sections = raw["sections"]
    document = identify_document(raw)
    # The subject map ships with the compliance review only.
    type_map = json.load(open(TYPE_MAP)) if os.path.isfile(TYPE_MAP) else None
    control = None
    if doc_control:
        control = doc_control.run(raw, document, sections, today=today,
                                  filename=args.name or os.path.basename(path),
                                  strict_template=args.strict_template,
                                  conventions=False if args.no_conventions else None)
    # A bare header value the revision history corroborates is a revision.
    if (control and control["header_revision_confidence"] == "inferred-corroborated"
            and document["revision_confidence"] in ("uncorroborated", "not found")):
        document["revision"] = control["header_revision"]
        document["revision_confidence"] = "inferred-corroborated"
        document["revision_found_in"] = "header"

    if not raw["headers"]:
        if raw["format"] == "markdown":
            warnings.append(
                "This is a markdown or plain-text file, so it has no page header, "
                "footer, approval block or page numbering to read. Document "
                "identification, approval and the header/footer checks cannot be "
                "performed on this file - say so rather than reporting them as "
                "passed or failed, and ask for the controlled .docx or .pdf if they "
                "matter.")
        else:
            warnings.append("No page header could be read. Document identification "
                            "cannot be completed from this file.")
    if document["revision_confidence"] == "uncorroborated":
        warnings.append("The revision was inferred from a bare number in the page "
                        "header, not from a 'Rev.' label. Report it as REVIEW, not as fact.")
    if document["revision"] is None:
        warnings.append("No revision could be read from the header, footer or front matter.")
    if raw["heading_number_source"] == "inferred":
        warnings.append("Heading numbers were guessed from the text rather than rebuilt "
                        "from the template's numbering. Prefer heading titles over section "
                        "numbers when citing a finding.")
    body_words = sum(len(section_text(s).split()) for s in sections)
    if body_words < 120 and not raw.get("fatal"):
        warnings.append("Very little text was read (%d words). Check that the file is the "
                        "SOP and not a cover sheet." % body_words)

    out = {
        "file": os.path.abspath(path),
        "format": raw["format"],
        "document": document,
        "headers": raw["headers"],
        "footers": raw["footers"],
        "heading_number_source": raw["heading_number_source"],
        "custom_properties": {k: v for k, v in (raw.get("custom_properties") or {}).items()
                              if k.strip("#").upper() in ("TITLE", "NUMBER", "REVISION", "STATUS",
                                                          "DATE_PUBLISHED", "DATE_APPROVED")},
        "sections": [
            {
                "number": s.get("number"),
                "heading": s.get("heading"),
                "title": s.get("title"),
                "level": s.get("level"),
                "number_source": s.get("number_source"),
                "label": section_label(s),
                "word_count": len(section_text(s).split()),
                "text": section_text(s),
                "tables": s.get("tables") or [],
            }
            for s in sections
        ],
        "canonical_parts": find_canonical_parts(sections),
        "normative": harvest_normative(sections),
        "vague_terms": harvest_vague(sections),
        "citations": harvest_citations(sections),
        "internal_refs": harvest_simple(sections, FORM_RE, ["value"]),
        "roles": harvest_simple(sections, ROLE_RE, ["value"]),
        "retention_statements": harvest_simple(sections, RETENTION_RE, ["value", "sentence"]),
        "placeholders": harvest_simple(sections, PLACEHOLDER_RE, ["value", "sentence"]),
        "topic_signals": score_topics(sections, type_map) if type_map else [],
        "stats": {
            "sections": len(sections),
            "body_words": body_words,
            "tables": sum(len(s.get("tables") or []) for s in sections),
        },
        "warnings": warnings,
    }

    if control:
        out["document_control"] = control
    out["consistency"] = consistency.scan(out, own_ids=[d["id"] for d in document["doc_ids"]])

    os.makedirs(args.out, exist_ok=True)
    dest = os.path.join(args.out, "extract.json")
    with open(dest, "w") as fh:
        json.dump(out, fh, indent=2)

    print("wrote %s" % dest)
    print("  %s rev %s - %s" % (document["doc_id"] or "(no doc id)",
                                document["revision"] or "?",
                                (document["title"] or document["header_title"] or "(no title)")[:70]))
    print("  %d sections, %d words, %d citations, %d vague terms"
          % (len(sections), body_words, len(out["citations"]), len(out["vague_terms"])))
    if control:
        dc = control["summary"]
        print("  document control: %s" % ", ".join(
            "%d %s" % (dc[k], k) for k in ("FAIL", "REVIEW", "PASS", "N/A") if dc.get(k)))
        for c in control["checks"]:
            if c["result"] == "FAIL":
                print("    FAIL %s %s" % (c["id"], c["check"]))
    cs = out["consistency"]["summary"]
    print("  consistency candidates: %s" % (", ".join(
        "%d %s" % (v, k.replace("_", " ")) for k, v in cs.items() if v) or "none"))
    missing = [k for k, v in out["canonical_parts"].items() if not v["found"]]
    if missing:
        print("  canonical parts not found by heading: %s" % ", ".join(missing))
    if out["topic_signals"]:
        print("  top topic signals: %s" % ", ".join(
            "%s (%.1f)" % (t["name"], t["score"]) for t in out["topic_signals"][:4]))
    for w in warnings:
        print("  WARNING: %s" % w)


if __name__ == "__main__":
    main()
