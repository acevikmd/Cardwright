import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "skills", "cardwright", "scripts"))


@pytest.fixture
def make_cards(tmp_path):
    """Write a cards.json from a list of note dicts and return its path."""

    def _make(notes, deck="Test::Deck", name="cards.json", **extra):
        data = {"cardwright": 1, "deck": deck, "notes": notes, **extra}
        path = tmp_path / name
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return str(path)

    return _make


def basic(front, back, guid="g1", **kw):
    return {"guid": guid, "type": "basic", "front": front, "back": back, **kw}


def cloze(text, extra="", guid="c1", **kw):
    return {"guid": guid, "type": "cloze", "text": text, "extra": extra, **kw}
