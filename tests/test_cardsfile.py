import json

import pytest
from cardwright.cardsfile import CardsFileError, assign_guids, load, new_guid

from tests.conftest import basic


def test_load_basic(make_cards):
    cards = load(make_cards([basic("Q?", "A")]))
    assert cards.deck == "Test::Deck"
    assert cards.notes[0].answers() == ["A"]


@pytest.mark.parametrize(
    "data, message",
    [
        ({"notes": []}, "deck"),
        ({"deck": "D"}, "notes"),
        ({"deck": "D", "notes": [{"type": "image"}]}, "type"),
        ({"deck": "D", "notes": [{"type": "basic", "tags": "x"}]}, "tags"),
        ({"cardwright": 9, "deck": "D", "notes": []}, "version"),
    ],
)
def test_load_rejects_bad_files(tmp_path, data, message):
    p = tmp_path / "c.json"
    p.write_text(json.dumps(data))
    with pytest.raises(CardsFileError, match=message):
        load(str(p))


def test_assign_guids_only_fills_missing(make_cards):
    path = make_cards([basic("Q1?", "A1", guid="keep-me"), {"type": "basic", "front": "Q2?", "back": "A2"}])
    assert assign_guids(path) == 1
    notes = json.load(open(path, encoding="utf-8"))["notes"]
    assert notes[0]["guid"] == "keep-me"
    assert notes[1]["guid"] and list(notes[1])[0] == "guid"
    assert assign_guids(path) == 0  # idempotent


def test_new_guid_is_random_and_short():
    gs = {new_guid() for _ in range(500)}
    assert len(gs) == 500
    assert all(8 <= len(g) <= 11 and "\t" not in g for g in gs)
