"""Extract text from course material and check that cards quote it faithfully.

Supported inputs: PDF, PPTX, DOCX, TXT and Markdown. PPTX and DOCX are read
with the standard library only. PDF uses ``pypdf`` if installed, otherwise the
``pdftotext`` command (poppler).

Every file is split into *units*: pages for PDF, slides for PPTX, and parts of
roughly equal size for DOCX/TXT/MD (which have no reliable page numbers). A
card's ``source.page`` refers to these unit numbers, starting at 1.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import zipfile
from dataclasses import dataclass
from difflib import SequenceMatcher
from xml.etree import ElementTree as ET

from .cardsfile import CardsFile
from .textutil import normalize, words

PART_CHARS = 2500
_NS = {
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
}
SUPPORTED = (".pdf", ".pptx", ".docx", ".txt", ".md", ".markdown")


@dataclass
class Unit:
    number: int
    text: str
    notes: str = ""  # speaker notes (PPTX only)

    @property
    def kind_empty(self) -> bool:
        return not self.text.strip()


class ExtractError(RuntimeError):
    pass


# ---------------------------------------------------------------- extraction


def extract(path: str) -> list[Unit]:
    ext = os.path.splitext(path)[1].lower()
    if not os.path.isfile(path):
        raise ExtractError("file not found: %s" % path)
    if ext == ".pdf":
        return _pdf(path)
    if ext == ".pptx":
        return _pptx(path)
    if ext == ".docx":
        return _split_parts(_docx_paragraphs(path))
    if ext in (".txt", ".md", ".markdown"):
        with open(path, encoding="utf-8", errors="replace") as fh:
            return _split_parts(re.split(r"\n\s*\n", fh.read()))
    raise ExtractError("unsupported file type %s (supported: %s). Convert it to PDF first, "
                       "e.g. libreoffice --headless --convert-to pdf FILE" % (ext, ", ".join(SUPPORTED)))


def _pdf(path: str) -> list[Unit]:
    try:
        from pypdf import PdfReader  # type: ignore
    except ImportError:
        PdfReader = None
    if PdfReader is not None:
        reader = PdfReader(path)
        return [Unit(i + 1, page.extract_text() or "") for i, page in enumerate(reader.pages)]
    if shutil.which("pdftotext"):
        out = subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, text=True, check=True).stdout
        pages = out.split("\f")
        if pages and not pages[-1].strip():
            pages = pages[:-1]
        return [Unit(i + 1, t) for i, t in enumerate(pages)]
    raise ExtractError("reading PDF needs 'pip install pypdf' or the pdftotext command; "
                       "alternatively read the PDF directly and skip source checks")


def _xml_text(root: ET.Element, para_tag: str, text_tag: str) -> str:
    paras = []
    for p in root.iter(para_tag):
        t = "".join(node.text or "" for node in p.iter(text_tag))
        if t.strip():
            paras.append(t)
    return "\n".join(paras)


def _pptx(path: str) -> list[Unit]:
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        pres = ET.fromstring(z.read("ppt/presentation.xml"))
        rels = ET.fromstring(z.read("ppt/_rels/presentation.xml.rels"))
        targets = {r.get("Id"): r.get("Target") for r in rels}
        order = []
        for sld in pres.iterfind("p:sldIdLst/p:sldId", _NS):
            rid = sld.get("{%s}id" % _NS["r"])
            target = targets.get(rid, "")
            order.append("ppt/" + target.lstrip("/").replace("ppt/", "", 1))
        units = []
        for i, slide_path in enumerate(order):
            root = ET.fromstring(z.read(slide_path))
            text = _xml_text(root, "{%s}p" % _NS["a"], "{%s}t" % _NS["a"])
            notes = ""
            rel_path = slide_path.replace("slides/", "slides/_rels/") + ".rels"
            if rel_path in names:
                for r in ET.fromstring(z.read(rel_path)):
                    if r.get("Type", "").endswith("/notesSlide"):
                        npath = os.path.normpath(os.path.join(os.path.dirname(slide_path), r.get("Target"))).replace("\\", "/")
                        if npath in names:
                            nroot = ET.fromstring(z.read(npath))
                            notes = _xml_text(nroot, "{%s}p" % _NS["a"], "{%s}t" % _NS["a"])
                            # Notes slides repeat the slide number as text; drop a bare number.
                            notes = "\n".join(line for line in notes.splitlines() if not line.strip().isdigit())
            units.append(Unit(i + 1, text, notes))
        return units


def _docx_paragraphs(path: str) -> list[str]:
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read("word/document.xml"))
    body = root.find("w:body", _NS)
    paras = []
    for child in body if body is not None else []:
        if child.tag == "{%s}tbl" % _NS["w"]:
            for row in child.iter("{%s}tr" % _NS["w"]):
                cells = [_xml_text(c, "{%s}p" % _NS["w"], "{%s}t" % _NS["w"]).replace("\n", " ")
                         for c in row.iter("{%s}tc" % _NS["w"])]
                paras.append(" | ".join(cells))
        else:
            t = "".join(n.text or "" for n in child.iter("{%s}t" % _NS["w"]))
            if t.strip():
                paras.append(t)
    return paras


def _split_parts(paragraphs: list[str]) -> list[Unit]:
    units, buf, size = [], [], 0
    for p in paragraphs:
        p = p.strip()
        if not p:
            continue
        if buf and size + len(p) > PART_CHARS:
            units.append(Unit(len(units) + 1, "\n\n".join(buf)))
            buf, size = [], 0
        buf.append(p)
        size += len(p)
    if buf:
        units.append(Unit(len(units) + 1, "\n\n".join(buf)))
    return units


def unit_label(path: str) -> str:
    ext = os.path.splitext(path)[1].lower()
    return {".pdf": "Page", ".pptx": "Slide"}.get(ext, "Part")


def to_markdown(path: str, units: list[Unit], pages: set[int] | None = None) -> str:
    label = unit_label(path)
    out = ["# %s" % os.path.basename(path), ""]
    for u in units:
        if pages and u.number not in pages:
            continue
        out.append("## %s %d" % (label, u.number))
        out.append(u.text.strip() or "_(no text on this %s: it may be image-only; look at it as an image)_" % label.lower())
        if u.notes.strip():
            out.append("")
            out.append("**Speaker notes:** " + u.notes.strip())
        out.append("")
    return "\n".join(out)


def plan_chunks(units: list[Unit], max_chars: int) -> list[tuple[int, int, int]]:
    """Group consecutive units into chunks under max_chars: (first, last, chars)."""
    chunks, start, size, prev = [], None, 0, 0
    for u in units:
        n = len(u.text) + len(u.notes)
        if start is not None and size + n > max_chars:
            chunks.append((start, prev, size))
            start, size = None, 0
        if start is None:
            start = u.number
        size += n
        prev = u.number
    if start is not None:
        chunks.append((start, prev, size))
    return chunks


def parse_pages(spec: str | None) -> set[int] | None:
    if not spec:
        return None
    pages: set[int] = set()
    for part in spec.split(","):
        part = part.strip()
        if "-" in part:
            a, b = part.split("-", 1)
            pages.update(range(int(a), int(b) + 1))
        elif part:
            pages.add(int(part))
    return pages


# ------------------------------------------------------------ source checking


@dataclass
class SourceResult:
    note: str
    status: str  # ok | wrong-page | approximate | not-found | no-source | file-missing
    detail: str = ""

    @property
    def severity(self) -> str:
        if self.status in ("ok",):
            return "ok"
        if self.status in ("not-found", "file-missing"):
            return "error"
        return "warning"

    def as_dict(self) -> dict:
        return {"note": self.note, "status": self.status, "severity": self.severity, "detail": self.detail}

    def __str__(self) -> str:
        return "%s %s [%s] %s" % (self.severity.upper(), self.status, self.note, self.detail)


def _fuzzy_best(quote_words: list[str], text_words: list[str]) -> float:
    n = len(quote_words)
    if not n or not text_words:
        return 0.0
    target = " ".join(quote_words)
    best = 0.0
    step = max(1, n // 4)
    for i in range(0, max(1, len(text_words) - n + 1), step):
        window = " ".join(text_words[i:i + n + 2])
        best = max(best, SequenceMatcher(None, target, window).ratio())
        if best >= 0.99:
            break
    return best


def check_sources(cards: CardsFile, sources_dir: str | None = None, threshold: float = 0.85) -> list[SourceResult]:
    base = sources_dir or cards.base_dir
    cache: dict[str, list[Unit] | Exception] = {}
    results = []
    for note in cards.notes:
        if note.delete:
            continue
        src = note.source or {}
        file, quote, page = src.get("file"), src.get("quote"), src.get("page")
        if not file or not quote:
            results.append(SourceResult(note.label, "no-source", "no source file/quote"))
            continue
        path = file if os.path.isabs(file) else os.path.join(base, file)
        if path not in cache:
            try:
                cache[path] = extract(path)
            except Exception as exc:  # noqa: BLE001 - report any reader failure
                cache[path] = exc
        units = cache[path]
        if isinstance(units, Exception):
            results.append(SourceResult(note.label, "file-missing", str(units)))
            continue
        q = normalize(quote)
        hits = [u.number for u in units if q in normalize(u.text + "\n" + u.notes)]
        if hits:
            if page is None or page in hits:
                results.append(SourceResult(note.label, "ok", "%s %s" % (unit_label(path).lower(), page or hits[0])))
            else:
                results.append(SourceResult(note.label, "wrong-page", "quote found on %s %s, not %s"
                                            % (unit_label(path).lower(), hits, page)))
            continue
        qwords = words(quote)
        scored = [(_fuzzy_best(qwords, words(u.text + " " + u.notes)), u.number) for u in units]
        score, where = max(scored) if scored else (0.0, None)
        if score >= threshold:
            results.append(SourceResult(note.label, "approximate", "closest match %.0f%% on %s %s; quote it exactly"
                                        % (score * 100, unit_label(path).lower(), where)))
        else:
            results.append(SourceResult(note.label, "not-found", "quote not in %s (best match %.0f%%); "
                                        "the card may not be supported by the material" % (file, score * 100)))
    return results
