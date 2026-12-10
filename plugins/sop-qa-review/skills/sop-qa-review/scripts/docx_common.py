#!/usr/bin/env python3
"""Shared .docx traversal helpers for the SOP review scripts (kept in shared/, copied into each plugin).

Reads a Word document the way a reader sees it: the section tree, heading
numbers rebuilt from numbering.xml, header and footer parts, and text that
templates lock inside content controls and fields.
"""
import re

try:
    from docx.oxml.ns import qn
    from docx.table import Table
    from docx.text.paragraph import Paragraph
except ImportError:  # pragma: no cover
    import sys

    sys.exit("python-docx is required: pip install python-docx")


# --------------------------------------------------------------------------
# Patterns shared across the skill
# --------------------------------------------------------------------------

#: Controlled-document identifiers, in the forms Pillar uses:
#:   DES-0028, UM-0106, LB-0669, SRS-219, TP-0011      prefix and number
#:   WI-7.4.3-01, QM-4.2.2-01, FM-4.2.4-02             prefix, QMS clause, sequence
#:   Form-0001, FORM-0255, Form 0344                   forms and templates
DOC_ID_RE = re.compile(
    r"(?<![A-Za-z0-9])(?:"
    r"([A-Z]{2,5})-(\d+(?:\.\d+){1,3}-\d{1,3})"      # WI-7.4.3-01
    r"|([A-Z]{2,5})-(\d{3,6})"                        # DES-0028
    r"|(F[Oo][Rr][Mm])[\s\-]?(\d{3,5})"                # Form-0001, FORM-0255, Form 0344
    r")(?![A-Za-z0-9])")

#: Prefixes that look like a document id but name a standard or a regulator:
#: "ISO-13485", "IEC-62304", "CFR-820" are citations, not controlled documents.
STANDARD_PREFIXES = {
    "ISO", "IEC", "EN", "BS", "DIN", "JIS", "ASTM", "AAMI", "ANSI", "CLSI", "ICH",
    "CFR", "USC", "UL", "USP", "GHTF", "IMDRF", "MDCG", "MDSAP", "FDA", "CE", "TR",
    "TS", "NIST", "IEEE", "AMD", "CSA", "GB", "YY", "ISBN", "ISSN", "DOI", "ISTA",
    "MIL", "STD", "ASQ", "ASSP", "EP", "MM", "HE",
}


def document_ids(text):
    """Controlled-document ids in a text, in order, without standards citations.

    "FORM-0255", "Form 0344" and "Form-0344" are one family and come back as
    "Form-0255", "Form-0344".
    """
    out = []
    for m in DOC_ID_RE.finditer(text or ""):
        if m.group(5):
            key = "Form-%s" % m.group(6)
        else:
            prefix, number = (m.group(1), m.group(2)) if m.group(1) else (m.group(3), m.group(4))
            if prefix in STANDARD_PREFIXES:
                continue
            key = "%s-%s" % ("Form" if prefix == "FORM" else prefix, number)
        if key not in out:
            out.append(key)
    return out


#: "Rev. 2", "Rev 2", "Revision B", "Version 1.0"
REV_RE = re.compile(
    r"\b(?:Rev(?:ision)?|Ver(?:sion)?)\.?\s*[:\-]?\s*([0-9]+(?:\.[0-9]+)?[A-Z]?|[A-Z])\b",
    re.I,
)

#: A numbered heading: "5.2 Acceptance Criteria"
HEADING_NUM_RE = re.compile(r"^(\d+(?:\.\d+)*)\.?\s+(\S.*)$")

#: Lines that start with a number but are citations, dates or quantities,
#: not headings. Checked before the numbered-heading guess.
NOT_A_HEADING_RE = re.compile(
    r"^\d+\s*(?:CFR|USC|%|degrees?|deg\b|°|mL|uL|µL|mg|ng|mm|cm|hours?|hrs?|days?|"
    r"minutes?|min\b|months?|years?|x\b)",
    re.I,
)


def major_revision(rev):
    """The major component of a revision: "8.04" -> "8", "B" -> "B"."""
    if rev is None:
        return None
    r = str(rev).strip().upper()
    m = re.match(r"^(\d+)", r)
    return m.group(1) if m else r


def revision_sort_key(rev):
    """Order revisions so the newest sorts highest.

    Handles numeric ("1", "2", "10", "1.1") and alphabetic ("A", "B") schemes.
    Returns a tuple so numeric and alphabetic revisions never compare directly.
    """
    if rev is None:
        return (-1, ())
    r = str(rev).strip().upper()
    if not r:
        return (-1, ())
    m = re.fullmatch(r"(\d+(?:\.\d+)*)([A-Z]?)", r)
    if m:
        parts = tuple(int(p) for p in m.group(1).split("."))
        suffix = ord(m.group(2)) - 64 if m.group(2) else 0
        return (1, parts + (suffix,))
    if re.fullmatch(r"[A-Z]+", r):
        value = 0
        for ch in r:
            value = value * 26 + (ord(ch) - 64)
        return (0, (value,))
    return (-1, (r,))


# --------------------------------------------------------------------------
# Traversal
# --------------------------------------------------------------------------

def _block_children(elm):
    """Paragraph and table elements under a body / cell / header element, with
    block-level content controls (w:sdt) opened. Templates lock header and
    footer text inside content controls; without this their text is invisible."""
    for child in elm.iterchildren():
        if child.tag in (qn("w:p"), qn("w:tbl")):
            yield child
        elif child.tag == qn("w:sdt"):
            content = child.find(qn("w:sdtContent"))
            if content is not None:
                for inner in _block_children(content):
                    yield inner


def iter_block_items(parent):
    """Yield paragraphs and tables of a body / cell / header in document order.

    ``document.paragraphs`` does not reach header or footer parts, and it
    silently drops tables and anything inside a content control; this walks
    the XML children instead.
    """
    elm = parent.element.body if hasattr(parent, "element") and hasattr(parent.element, "body") else parent._element
    for child in _block_children(elm):
        if child.tag == qn("w:p"):
            yield Paragraph(child, parent)
        else:
            yield Table(child, parent)


_MC_FALLBACK = "{http://schemas.openxmlformats.org/markup-compatibility/2006}Fallback"


def para_text(p):
    """The text of a paragraph as Word shows it.

    ``paragraph.text`` reads only the runs that are direct children, so text
    inside an inline content control, a field result inside one, or a text box
    comes back empty. This reads every w:t below the paragraph, leaving out
    field codes (w:instrText), deleted text (w:delText) and the fallback copy
    of a drawing.
    """
    elm = p._p if hasattr(p, "_p") else p
    out = []

    def walk(node):
        for child in node.iterchildren():
            tag = child.tag
            if tag == _MC_FALLBACK or tag in (qn("w:instrText"), qn("w:delText"), qn("w:pPr"),
                                              qn("w:rPr")):
                continue
            if tag == qn("w:t"):
                out.append(child.text or "")
            elif tag == qn("w:tab"):
                out.append("\t")
            elif tag in (qn("w:br"), qn("w:cr")):
                out.append("\n")
            else:
                walk(child)

    walk(elm)
    return "".join(out)


def cell_text(cell):
    """Text of a table cell, content controls and nested tables included."""
    tc = cell._tc if hasattr(cell, "_tc") else cell
    parts = []
    for child in _block_children(tc):
        if child.tag == qn("w:p"):
            parts.append(para_text(child))
        else:
            for row in child.iter(qn("w:tr")):
                parts.append(" ".join(cell_text(c) for c in row.iterchildren(qn("w:tc"))))
    return "\n".join(parts)


def para_level(p):
    """List nesting level of a paragraph (0 = top level, 1 = sub-item ...)."""
    ppr = p._p.pPr
    if ppr is not None and ppr.numPr is not None and ppr.numPr.ilvl is not None:
        return int(ppr.numPr.ilvl.val)
    indent = p.paragraph_format.left_indent
    if indent is not None and indent.pt > 54:
        return 1
    return 0


def table_rows(tbl):
    """Rows of a table as lists of cells, with merged cells de-duplicated."""
    rows = []
    for row in tbl.rows:
        cells, seen = [], set()
        for c in row.cells:  # merged cells repeat; keep the first occurrence
            if id(c._tc) in seen:
                continue
            seen.add(id(c._tc))
            cells.append(c)
        rows.append(cells)
    return rows


def table_text_rows(tbl):
    """Rows of a table as lists of plain strings."""
    return [[cell_text(c).strip() for c in row] for row in table_rows(tbl)]


def text_of(container):
    """All text of a body / header / footer, tables included, in order."""
    parts = []
    for block in iter_block_items(container):
        if isinstance(block, Paragraph):
            parts.append(para_text(block))
        else:
            for row in table_text_rows(block):
                parts.append(" | ".join(row))
    return "\n".join(t for t in parts if t.strip())


def heading_level(p, allow_text_fallback=True):
    """Outline level of a paragraph, or None if it is not a heading.

    Uses the style name first, then an explicit outline level, then - only when
    ``allow_text_fallback`` - a numbered-heading text pattern, so documents
    built from a template that does not use Word's Heading styles still produce
    a section tree.

    Pass ``allow_text_fallback=False`` for a document whose Heading styles
    already carry the numbering. There, a body paragraph beginning with a
    dotted number is a numbered *step* ("5.6.6 If acceptance criteria are not
    met ..."), not a section, and promoting it would invent sections and make
    ordinary edits look like structural changes.
    """
    style = (p.style.name if p.style is not None else "") or ""
    m = re.match(r"^Heading\s+(\d+)$", style, re.I)
    if m:
        return int(m.group(1))
    if style.strip().lower() == "title":
        return 0
    ppr = p._p.pPr
    if ppr is not None:
        outline = ppr.find(qn("w:outlineLvl"))
        if outline is not None:
            val = outline.get(qn("w:val"))
            if val is not None and val.isdigit() and int(val) < 9:
                return int(val) + 1

    # Below here we are guessing from the text alone. A bulleted or numbered
    # list item is never a heading, however much it looks like one - a
    # reference list entry such as "21 CFR 820 Quality System Regulation"
    # otherwise becomes "Section 21".
    if not allow_text_fallback:
        return None
    if ppr is not None and ppr.numPr is not None:
        return None
    if "list" in style.strip().lower():
        return None

    text = para_text(p).strip()
    if NOT_A_HEADING_RE.match(text):
        return None
    m = HEADING_NUM_RE.match(text)
    if m and len(text) < 120:
        return m.group(1).count(".") + 1
    return None


# --------------------------------------------------------------------------
# Heading numbers
#
# Most controlled templates number their headings through the Heading styles'
# linked multilevel list, which means the number Word displays appears nowhere
# in the file's text and nowhere on the paragraph. It has to be rebuilt from
# styles.xml and numbering.xml the way Word builds it, or every finding that
# cites a section number is guesswork.
# --------------------------------------------------------------------------

#: Headings that carry their own label and are not part of the numbered run.
SELF_LABELLED_HEADING_RE = re.compile(r"^\s*(APPENDIX|ANNEX|ATTACHMENT|EXHIBIT)\b", re.I)

_ROMAN = [
    (1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"),
    (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I"),
]


def _roman(n):
    out = []
    for value, letter in _ROMAN:
        while n >= value:
            out.append(letter)
            n -= value
    return "".join(out)


def _letter(n):
    out = ""
    while n > 0:
        n, rem = divmod(n - 1, 26)
        out = chr(65 + rem) + out
    return out


def format_counter(fmt, n):
    """Render one counter in a Word numFmt."""
    fmt = (fmt or "decimal").lower()
    if fmt == "upperroman":
        return _roman(n)
    if fmt == "lowerroman":
        return _roman(n).lower()
    if fmt == "upperletter":
        return _letter(n)
    if fmt == "lowerletter":
        return _letter(n).lower()
    if fmt == "decimalzero":
        return f"{n:02d}"
    if fmt == "none":
        return ""
    return str(n)


def heading_style_numbering(document):
    """Heading outline level -> (numId, ilvl), read from the Heading styles."""
    out = {}
    try:
        styles_root = document.styles.element
    except Exception:
        return out
    for st in styles_root.findall(qn("w:style")):
        name_el = st.find(qn("w:name"))
        if name_el is None:
            continue
        name = name_el.get(qn("w:val")) or ""
        m = re.match(r"^heading\s*(\d)$", name.strip(), re.I)
        if not m:
            continue
        level = int(m.group(1))
        ppr = st.find(qn("w:pPr"))
        if ppr is None:
            continue
        numpr = ppr.find(qn("w:numPr"))
        if numpr is None:
            continue
        num_id = numpr.find(qn("w:numId"))
        if num_id is None or num_id.get(qn("w:val")) is None:
            continue
        ilvl_el = numpr.find(qn("w:ilvl"))
        ilvl = int(ilvl_el.get(qn("w:val"))) if ilvl_el is not None else level - 1
        out[level] = (int(num_id.get(qn("w:val"))), ilvl)
    return out


def numbering_definitions(document):
    """numId -> {ilvl: {start, numFmt, lvlText}}, following abstractNum and overrides."""
    try:
        root = document.part.numbering_part.element
    except Exception:
        return {}

    def read_levels(parent):
        levels = {}
        for lvl in parent.findall(qn("w:lvl")):
            if lvl.get(qn("w:ilvl")) is None:
                continue
            ilvl = int(lvl.get(qn("w:ilvl")))
            start = lvl.find(qn("w:start"))
            fmt = lvl.find(qn("w:numFmt"))
            text = lvl.find(qn("w:lvlText"))
            levels[ilvl] = {
                "start": int(start.get(qn("w:val"))) if start is not None and start.get(qn("w:val")) else 1,
                "numFmt": fmt.get(qn("w:val")) if fmt is not None else "decimal",
                "lvlText": text.get(qn("w:val")) if text is not None else "%1.",
            }
        return levels

    abstract = {}
    for an in root.findall(qn("w:abstractNum")):
        if an.get(qn("w:abstractNumId")) is None:
            continue
        abstract[int(an.get(qn("w:abstractNumId")))] = read_levels(an)

    nums = {}
    for num in root.findall(qn("w:num")):
        if num.get(qn("w:numId")) is None:
            continue
        nid = int(num.get(qn("w:numId")))
        ai = num.find(qn("w:abstractNumId"))
        if ai is None or ai.get(qn("w:val")) is None:
            continue
        levels = {k: dict(v) for k, v in abstract.get(int(ai.get(qn("w:val"))), {}).items()}
        for ov in num.findall(qn("w:lvlOverride")):
            if ov.get(qn("w:ilvl")) is None:
                continue
            ilvl = int(ov.get(qn("w:ilvl")))
            level = levels.setdefault(ilvl, {"start": 1, "numFmt": "decimal", "lvlText": "%1."})
            so = ov.find(qn("w:startOverride"))
            if so is not None and so.get(qn("w:val")):
                level["start"] = int(so.get(qn("w:val")))
            inner = ov.find(qn("w:lvl"))
            if inner is not None:
                sub = read_levels(ov).get(ilvl)
                if sub:
                    level.update(sub)
        nums[nid] = levels
    return nums


class HeadingNumberer:
    """Rebuilds the heading number Word would display, one heading at a time.

    Call `number_for(paragraph, level)` for each heading **in document order**;
    it advances the counters and returns the number, or None for a heading that
    Word leaves unnumbered.

    Deliberately stateful rather than returning a paragraph -> number mapping:
    lxml creates a fresh Python proxy for the same underlying node on each
    traversal, so `id(paragraph._p)` is not stable between two walks of the
    document and using it as a key silently attaches numbers to the wrong
    paragraphs.

    Left out of the numbered sequence, because Word leaves them out too:
      * empty headings;
      * heading-styled paragraphs carrying their *own* numPr, which are list
        items that borrowed a Heading style rather than real headings;
      * headings that label themselves ("APPENDIX A - ..."), which templates
        keep outside the numbered run.
    """

    def __init__(self, document):
        style_num = heading_style_numbering(document)
        defs = numbering_definitions(document)
        self.level_defs = {}
        for level, (num_id, ilvl) in style_num.items():
            spec = defs.get(num_id, {}).get(ilvl)
            if spec:
                self.level_defs[level] = (ilvl, spec)
        self.source = "resolved" if self.level_defs else "inferred"
        self.counters = {}
        self._spec_by_ilvl = {li: sp for (li, sp) in self.level_defs.values()}
        # Content under an unnumbered heading is unnumbered too: steps inside
        # "APPENDIX C" must not come out as 7.1, 7.2 ... and collide with the
        # real section 7.
        self._suppress_below = None

    def _start(self, ilvl):
        spec = self._spec_by_ilvl.get(ilvl)
        return spec.get("start", 1) if spec else 1

    def number_for(self, paragraph, level):
        if level is None or level == 0:
            return None
        text = (para_text(paragraph) or "").strip()
        if not text:
            return None
        ppr = paragraph._p.pPr
        if ppr is not None and ppr.numPr is not None:
            return None

        ilvl = self.level_defs.get(level, (level - 1, None))[0]

        if SELF_LABELLED_HEADING_RE.match(text):
            # Unnumbered itself, and everything nested under it is unnumbered.
            self._suppress_below = ilvl
            return None
        if self._suppress_below is not None:
            if ilvl > self._suppress_below:
                return None
            self._suppress_below = None

        self.counters[ilvl] = self.counters.get(ilvl, self._start(ilvl) - 1) + 1
        for deeper in [k for k in self.counters if k > ilvl]:
            del self.counters[deeper]

        parts = []
        for i in range(ilvl + 1):
            spec = self._spec_by_ilvl.get(i)
            value = self.counters.get(i, self._start(i))
            parts.append(format_counter(spec.get("numFmt") if spec else "decimal", value))

        spec = self.level_defs.get(level, (None, None))[1]
        lvl_text = spec.get("lvlText") if spec else None
        if lvl_text:
            rendered = lvl_text
            for i, value in enumerate(parts, start=1):
                rendered = rendered.replace(f"%{i}", value)
            rendered = re.sub(r"%\d", "", rendered)
        else:
            rendered = ".".join(parts)
        rendered = rendered.strip().strip(".").strip()
        return rendered or None


def normalise(text):
    """Collapse whitespace and unify the dashes/quotes Word likes to swap."""
    if not text:
        return ""
    t = str(text)
    for a, b in (("–", "-"), ("—", "-"), ("−", "-"),
                 ("‘", "'"), ("’", "'"),
                 ("“", '"'), ("”", '"'),
                 (" ", " ")):
        t = t.replace(a, b)
    return re.sub(r"\s+", " ", t).strip()
