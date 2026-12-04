"""End-to-end tests against Anki's real import code (skipped if anki/genanki are missing)."""

import json
import os
import shutil
import tempfile
import time

import pytest

genanki = pytest.importorskip("genanki")
anki_collection = pytest.importorskip("anki.collection")

from cardwright.ankilib import inspect, simulate  # noqa: E402
from cardwright.apkg import BASIC_NAME, build  # noqa: E402
from cardwright.cardsfile import load  # noqa: E402
from cardwright.export import export_text  # noqa: E402

from tests.conftest import basic, cloze  # noqa: E402

Collection = anki_collection.Collection


def _open(work):
    return Collection(os.path.join(work, "c.anki2"))


def _import_apkg(col, path):
    req = anki_collection.ImportAnkiPackageRequest(
        package_path=path, options=anki_collection.ImportAnkiPackageOptions(with_scheduling=True))
    return col.import_anki_package(req)


def _review(col, rating=3):
    from anki.scheduler.v3 import CardAnswer

    for cid in col.find_cards(""):
        card = col.get_card(cid)
        card.start_timer()
        states = col._backend.get_scheduling_states(cid)
        col.sched.answer_card(col.sched.build_answer(card=card, states=states, rating=CardAnswer.EASY))


@pytest.fixture
def deck(make_cards, tmp_path):
    path = make_cards([
        basic("Which GLUT mediates insulin-dependent glucose uptake?", "GLUT4", guid="Ga1"),
        cloze("Spinal nerves: cervical {{c1::8}}, thoracic {{c1::12}}", guid="Gb2"),
        basic("pH of the stomach < what?", "about 2 & below", guid="Gc3", tags=["past-exam"]),
    ], deck="Med::Biochem::Lecture 01 - Test")
    return path


def test_build_imports_cleanly(deck, tmp_path):
    out = str(tmp_path / "v1.apkg")
    stats = build(load(deck), out)
    assert stats["notes"] == 3
    report = simulate(out)
    assert report["ok"] and report["new"] == 3 and report["empty_cards"] == 0
    assert "Med::Biochem::Lecture 01 - Test" in report["decks"]


def test_update_keeps_review_history(deck, tmp_path):
    v1 = str(tmp_path / "v1.apkg")
    build(load(deck), v1)

    # The user imports v1 and reviews every card; we export their deck with scheduling.
    work = tempfile.mkdtemp()
    col = _open(work)
    _import_apkg(col, v1)
    _review(col)
    user_deck = str(tmp_path / "user.apkg")
    from anki.collection import ExportAnkiPackageOptions

    col.export_anki_package(out_path=user_deck, limit=None, options=ExportAnkiPackageOptions(
        with_scheduling=True, with_deck_configs=False, with_media=True, legacy=False))
    col.close()
    shutil.rmtree(work)

    # Correct one card and add one; same GUIDs for the rest.
    data = json.load(open(deck, encoding="utf-8"))
    data["notes"][0]["back"] = "GLUT4 (muscle and adipose tissue)"
    data["notes"].append(basic("Which GLUT transports fructose?", "GLUT5", guid="Gd4"))
    json.dump(data, open(deck, "w", encoding="utf-8"))
    time.sleep(1.1)  # Anki compares modification times in whole seconds
    v2 = str(tmp_path / "v2.apkg")
    build(load(deck), v2)

    report = simulate(v2, base=user_deck)
    assert report["ok"], report["problems"]
    assert report["new"] == 1
    assert report["updated"] >= 1
    assert report["revlog_before"] == report["revlog_after"] == 3
    assert report["notes_after"] == 4


def test_type_change_is_reported_as_conflict(deck, tmp_path):
    v1 = str(tmp_path / "v1.apkg")
    build(load(deck), v1)
    data = json.load(open(deck, encoding="utf-8"))
    data["notes"][0] = cloze("Insulin-dependent uptake: {{c1::GLUT4}}", guid="Ga1")
    json.dump(data, open(deck, "w", encoding="utf-8"))
    v2 = str(tmp_path / "v2.apkg")
    build(load(deck), v2)
    report = simulate(v2, base=v1)
    assert not report["ok"]
    assert report["conflicting"] == 1


def test_inspect_round_trip(deck, tmp_path):
    v1 = str(tmp_path / "v1.apkg")
    build(load(deck), v1)
    data = inspect(v1)
    assert data["deck"] == "Med::Biochem::Lecture 01 - Test"
    by_guid = {n["guid"]: n for n in data["notes"]}
    assert by_guid["Gc3"]["front"] == "pH of the stomach < what?"
    assert by_guid["Gc3"]["tags"] == ["past-exam"]
    assert by_guid["Gb2"]["type"] == "cloze"
    # Rebuilding from the inspected file updates instead of duplicating.
    p = str(tmp_path / "inspected.json")
    json.dump(data, open(p, "w", encoding="utf-8"))
    v2 = str(tmp_path / "v2.apkg")
    build(load(p), v2)
    report = simulate(v2, base=v1)
    assert report["ok"] and report["new"] == 0


def test_tsv_import_updates_by_guid(deck, tmp_path):
    from anki.collection import ImportCsvRequest

    v1 = str(tmp_path / "v1.apkg")
    build(load(deck), v1)
    data = json.load(open(deck, encoding="utf-8"))
    data["notes"][0]["back"] = "GLUT4 (updated)"
    json.dump(data, open(deck, "w", encoding="utf-8"))
    tsv = str(tmp_path / "cards.tsv")
    assert export_text(load(deck), tsv) == 3

    work = tempfile.mkdtemp()
    col = _open(work)
    _import_apkg(col, v1)
    meta = col.get_csv_metadata(path=tsv, delimiter=None)
    col.import_csv(ImportCsvRequest(path=tsv, metadata=meta))
    assert col.note_count() == 3
    nid = col.find_notes('"note:%s" GLUT4' % BASIC_NAME)
    backs = [col.get_note(n)["Back"] for n in nid]
    assert "GLUT4 (updated)" in backs
    col.close()
    shutil.rmtree(work)


def test_same_age_update_is_reported(deck, tmp_path):
    v1 = str(tmp_path / "v1.apkg")
    build(load(deck), v1)
    data = json.load(open(deck, encoding="utf-8"))
    data["notes"][0]["back"] = "GLUT4 (changed within the same second)"
    json.dump(data, open(deck, "w", encoding="utf-8"))
    v2 = str(tmp_path / "v2.apkg")
    build(load(deck), v2)
    report = simulate(v2, base=v1)
    if report["updated"]:  # the clock ticked over between builds; nothing to test
        pytest.skip("builds landed in different seconds")
    assert not report["ok"] and report["not_updated"] == 1 and "Ga1" in report["not_updated_guids"]
