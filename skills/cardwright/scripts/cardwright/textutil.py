"""Text helpers shared by the checks: normalisation, HTML handling, cloze parsing."""

from __future__ import annotations

import html
import re
import unicodedata

# Tags that may appear in card fields and are passed through to Anki as HTML.
ALLOWED_TAGS = ("b", "i", "u", "em", "strong", "sub", "sup", "br", "code")

_ALLOWED_TAG_RE = re.compile(
    r"&lt;(/?(?:%s))\s*/?&gt;" % "|".join(ALLOWED_TAGS), re.IGNORECASE
)
_IMG_RE = re.compile(r'&lt;img\s+src=(?:&quot;|")([^"&<>]+)(?:&quot;|")\s*/?&gt;', re.IGNORECASE)
_TAG_RE = re.compile(r"<[^>]+>")
CLOZE_RE = re.compile(r"\{\{c(\d+)::(.*?)\}\}", re.DOTALL)
IMG_SRC_RE = re.compile(r'<img\s+src="([^"]+)"', re.IGNORECASE)


def render_field(text: str) -> str:
    """Turn a plain-text card field into safe Anki HTML.

    Everything is escaped, then a small allow-list of formatting tags and
    ``<img src="...">`` is restored. Newlines become ``<br>``. This means card
    authors can write ``pH < 7`` without breaking the card.
    """
    if not text:
        return ""
    out = html.escape(text, quote=False)
    out = _ALLOWED_TAG_RE.sub(lambda m: "<%s>" % m.group(1).lower(), out)
    out = _IMG_RE.sub(lambda m: '<img src="%s">' % m.group(1), out)
    out = out.replace("\r\n", "\n").replace("\n", "<br>")
    return out


def strip_html(text: str) -> str:
    """Remove tags and decode entities (used for comparisons, not output)."""
    text = re.sub(r"<br\s*/?>", " ", text or "", flags=re.IGNORECASE)
    return html.unescape(_TAG_RE.sub("", text))


def normalize(text: str) -> str:
    """Normalise text for matching: Unicode, case, quotes, hyphenation, spaces."""
    text = unicodedata.normalize("NFKC", strip_html(text))
    text = (
        text.replace("’", "'")
        .replace("‘", "'")
        .replace("“", '"')
        .replace("”", '"')
        .replace("–", "-")
        .replace("—", "-")
        .replace("­", "")
    )
    text = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", text)  # line-break hyphenation
    text = re.sub(r"\s+", " ", text)
    return text.casefold().strip()


def words(text: str) -> list[str]:
    return re.findall(r"\w+", normalize(text))


def cloze_parts(text: str) -> list[tuple[int, str]]:
    """Return (number, answer) for every cloze deletion; the hint is dropped."""
    parts = []
    for num, body in CLOZE_RE.findall(text or ""):
        answer = body.split("::", 1)[0]
        parts.append((int(num), answer))
    return parts


def cloze_blanked(text: str) -> str:
    """The visible part of a cloze note with every deletion removed."""
    return CLOZE_RE.sub(" ", text or "")
