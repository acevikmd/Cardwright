import json

import pytest
from cardwright.cli import main

from tests.conftest import basic, cloze


def test_ids_lint_and_questions(make_cards, tmp_path, capsys):
    path = make_cards([
        {"type": "basic", "front": "Which GLUT is insulin dependent?", "back": "GLUT4"},
        {"type": "cloze", "text": "Connexons have {{c1::six}} connexins."},
    ])
    assert main(["lint", path]) == 1  # missing GUIDs
    assert main(["ids", path]) == 0
    assert main(["lint", path]) == 0
    out = tmp_path / "q.md"
    assert main(["questions", path, "--out", str(out)]) == 0
    text = out.read_text()
    assert "GLUT4" not in text and "six" not in text and "[...]" in text


def test_check_reports_unsupported_card(make_cards, tmp_path, capsys):
    (tmp_path / "s.md").write_text("Desmoplakin anchors desmosomes to intermediate filaments.")
    path = make_cards([
        basic("What anchors desmosomes to intermediate filaments?", "Desmoplakin", guid="a",
              source={"file": "s.md", "page": 1, "quote": "Desmoplakin anchors desmosomes"}),
        basic("What anchors hemidesmosomes to laminin?", "Integrin α6β4", guid="b",
              source={"file": "s.md", "page": 1, "quote": "Integrin alpha6 beta4 binds laminin"}),
    ])
    assert main(["check", path]) == 1
    assert "not-found" in capsys.readouterr().out


def test_export_and_extract(make_cards, tmp_path, capsys):
    path = make_cards([basic("Q?", "A & B", tags=["past-exam"]), cloze("{{c1::x}} y", guid="c")])
    assert main(["export", path, "--format", "csv"]) == 0
    csv_text = (tmp_path / "cards.csv").read_text()
    assert csv_text.startswith("#separator:comma") and "A &amp; B" in csv_text and "Cardwright Cloze" in csv_text
    src = tmp_path / "notes.txt"
    src.write_text("one\n\ntwo")
    assert main(["extract", str(src), "--plan"]) == 0
    assert "1 units" in capsys.readouterr().out


def test_bad_file_exit_code(tmp_path, capsys):
    p = tmp_path / "bad.json"
    p.write_text("{not json")
    assert main(["lint", str(p)]) == 2
    assert "not valid JSON" in capsys.readouterr().err


def test_build_refuses_errors(make_cards, tmp_path):
    pytest.importorskip("genanki")
    path = make_cards([basic("", "")])
    assert main(["build", path]) == 1
    path = make_cards([basic("Q?", "A")], name="ok.json")
    assert main(["build", path]) == 0
    assert (tmp_path / "ok.apkg").exists()


def test_dupes_json(make_cards, capsys):
    path = make_cards([basic("Which GLUT is insulin dependent?", "GLUT4", guid="a"),
                       basic("Which GLUT is insulin-dependent?", "GLUT4", guid="b")])
    assert main(["dupes", path, "--json"]) == 0
    assert len(json.loads(capsys.readouterr().out)) == 1
