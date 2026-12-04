from cardwright.cardsfile import load
from cardwright.lint import lint
from cardwright.profile import Profile

from tests.conftest import basic, cloze


def codes(path, profile=None):
    return {f.code for f in lint(load(path), profile)}


def test_clean_cards_pass(make_cards):
    path = make_cards([
        basic("Which GLUT mediates insulin-dependent glucose uptake?", "GLUT4", guid="a"),
        cloze("Spinal nerves: cervical {{c1::8}}, thoracic {{c1::12}}, lumbar {{c1::5}}", guid="b"),
    ])
    assert codes(path) == set()


def test_missing_guid_and_duplicate_guid(make_cards):
    path = make_cards([
        {"type": "basic", "front": "Q?", "back": "A"},
        basic("Q2?", "B", guid="x"), basic("Q3?", "C", guid="x"),
    ])
    assert {"E001", "E011"} <= codes(path)


def test_two_questions_long_answer_and_list(make_cards):
    path = make_cards([
        basic("Where is it formed? On which day?", "Somewhere", guid="a"),
        basic("Long?", "x" * 300, guid="b"),
        basic("Which?", "a, b, c, d, e, f", guid="c"),
    ])
    assert {"W001", "W002", "W003"} <= codes(path)


def test_answer_in_question(make_cards):
    path = make_cards([basic("Is Desmoplakin a plaque protein of desmosomes?", "Desmoplakin")])
    assert "W004" in codes(path)


def test_leak_between_cards(make_cards):
    path = make_cards([
        basic("Which protein anchors desmosomes to intermediate filaments?", "Desmoplakin", guid="a"),
        basic("Which junction uses desmoplakin?", "Desmosome", guid="b"),
        basic("What is the cadherin of adherens junctions?", "E-cadherin (linked to actin by catenins)", guid="c"),
        basic("Through which proteins is E-cadherin linked to actin?", "Catenins", guid="d"),
    ])
    found = lint(load(path))
    assert any(f.code == "W005" and "Desmoplakin" in f.message for f in found)
    assert any(f.code == "W006" and "Catenins" in f.message for f in found)


def test_cloze_problems(make_cards):
    path = make_cards([
        cloze("No deletion here", guid="a"),
        cloze("{{c1::A}} {{c3::B}}", guid="b"),
        cloze("{{c1::x}} {{c2::y}} {{c3::z}} {{c4::w}}", guid="c"),
        cloze("Insulin uses {{c1::GLUT4}}; GLUT4 is in muscle", guid="d"),
    ])
    assert {"E004", "W010", "W011", "W004"} <= codes(path)


def test_basic_with_cloze_syntax(make_cards):
    assert "E003" in codes(make_cards([basic("{{c1::x}}?", "y")]))


def test_tags_and_profile(make_cards):
    path = make_cards([basic("Q?", "A", tags=["past-exam", "chapter3"])])
    assert "W030" not in codes(path)
    assert "W030" in codes(path, Profile(restrict_tags=True))
    assert "E012" in codes(make_cards([basic("Q?", "A", tags=["two words"])], name="t.json"))


def test_html_entities_and_unknown_tags(make_cards):
    path = make_cards([basic("pH &lt; 7?", "<span>acid</span>")])
    assert {"W031", "W032"} <= codes(path)


def test_media_must_exist(make_cards, tmp_path):
    path = make_cards([basic('<img src="x.png">', "A")])
    assert "E013" in codes(path)
    path = make_cards([basic('<img src="x.png">', "A", media=["x.png"])], name="m.json")
    assert "E014" in codes(path)
    (tmp_path / "x.png").write_bytes(b"\x89PNG")
    assert not {"E013", "E014"} & codes(path)


def test_bad_deck_name(make_cards):
    assert "E010" in codes(make_cards([basic("Q?", "A")], deck="A::::B"))


def test_deleted_notes_skip_content_checks(make_cards):
    path = make_cards([basic("", "", delete=True)])
    assert codes(path) == set()


def test_require_sources(make_cards):
    path = make_cards([basic("Q?", "A")])
    assert "W020" in codes(path, Profile(require_sources=True))
