from cardwright.cardsfile import load
from cardwright.dupes import entries_from_cards, find

from tests.conftest import basic, cloze


def test_finds_reworded_duplicates_and_cloze_variants(make_cards):
    path = make_cards([
        basic("Which GLUT mediates insulin-dependent glucose uptake?", "GLUT4", guid="a"),
        basic("Which GLUT mediates insulin dependent glucose uptake ?", "GLUT4", guid="b"),
        cloze("The cadherins of desmosomes are {{c1::desmoglein}} and desmocollin.", guid="c"),
        cloze("The cadherins of desmosomes are desmoglein and {{c1::desmocollin}}.", guid="d"),
        basic("Which connexin dominates in the heart?", "Connexin 43", guid="e"),
    ])
    pairs = find(entries_from_cards(load(path), "cards.json"))
    found = {(p.a.guid, p.b.guid) for p in pairs}
    assert ("a", "b") in found and ("c", "d") in found
    assert not any("e" in pair for pair in found)
    assert "same answer" in [p for p in pairs if p.a.guid == "a"][0].reason


def test_against_existing_and_same_guid_ignored(make_cards):
    new = load(make_cards([basic("What anchors desmosomes to keratin?", "Desmoplakin", guid="n")]))
    old = load(make_cards([basic("What anchors desmosomes to keratin filaments?", "Desmoplakin", guid="o"),
                           basic("What anchors desmosomes to keratin?", "Desmoplakin", guid="n")], name="old.json"))
    pairs = find(entries_from_cards(new, "new"), entries_from_cards(old, "old"))
    assert [p.b.guid for p in pairs] == ["o"]
