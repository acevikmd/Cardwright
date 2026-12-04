import pytest
from cardwright.cardsfile import load
from cardwright.sources import ExtractError, check_sources, extract, parse_pages, plan_chunks, to_markdown

from tests.conftest import basic

TEXT = [
    "Tight junctions seal the paracellular pathway.",
    "Desmosomes use desmoglein and desmocollin.",
    "Connexin 43 is the main connexin of the heart.",
]


@pytest.fixture
def pptx_file(tmp_path):
    pptx = pytest.importorskip("pptx")
    prs = pptx.Presentation()
    for i, line in enumerate(TEXT):
        slide = prs.slides.add_slide(prs.slide_layouts[1])
        slide.shapes.title.text = "Slide %d" % (i + 1)
        slide.placeholders[1].text = line
        slide.notes_slide.notes_text_frame.text = "Speaker note %d" % (i + 1)
    path = tmp_path / "deck.pptx"
    prs.save(path)
    return str(path)


@pytest.fixture
def docx_file(tmp_path):
    docx = pytest.importorskip("docx")
    d = docx.Document()
    for line in TEXT:
        d.add_paragraph(line)
    t = d.add_table(rows=1, cols=2)
    t.rows[0].cells[0].text = "GLUT4"
    t.rows[0].cells[1].text = "insulin-dependent"
    path = tmp_path / "notes.docx"
    d.save(path)
    return str(path)


@pytest.fixture
def pdf_file(tmp_path):
    canvas = pytest.importorskip("reportlab.pdfgen.canvas")
    path = tmp_path / "slides.pdf"
    c = canvas.Canvas(str(path))
    for line in TEXT:
        c.drawString(72, 720, line)
        c.showPage()
    c.showPage()  # an empty, "image-only" page
    c.save()
    return str(path)


def test_pptx_slides_and_notes(pptx_file):
    units = extract(pptx_file)
    assert [u.number for u in units] == [1, 2, 3]
    assert "desmoglein" in units[1].text
    assert units[2].notes == "Speaker note 3"
    md = to_markdown(pptx_file, units, {2})
    assert "## Slide 2" in md and "Slide 1" not in md.split("## Slide 2")[0].split("\n", 2)[-1]


def test_docx_paragraphs_and_tables(docx_file):
    units = extract(docx_file)
    assert len(units) == 1
    assert "GLUT4 | insulin-dependent" in units[0].text


def test_pdf_pages(pdf_file):
    pytest.importorskip("pypdf")
    units = extract(pdf_file)
    assert len(units) == 4
    assert "Connexin 43" in units[2].text
    assert not units[3].text.strip()
    assert "image-only" in to_markdown(pdf_file, units)


def test_text_parts_and_chunk_plan(tmp_path):
    p = tmp_path / "long.md"
    p.write_text("\n\n".join("Paragraph %d " % i + "x" * 900 for i in range(10)))
    units = extract(str(p))
    assert len(units) > 3
    chunks = plan_chunks(units, 5000)
    assert chunks[0][0] == 1 and chunks[-1][1] == len(units)
    assert all(size <= 5000 or first == last for first, last, size in chunks)


def test_unsupported_and_missing(tmp_path):
    with pytest.raises(ExtractError):
        extract(str(tmp_path / "nope.pdf"))
    p = tmp_path / "x.key"
    p.write_text("x")
    with pytest.raises(ExtractError, match="unsupported"):
        extract(str(p))


def test_parse_pages():
    assert parse_pages("1-3,7") == {1, 2, 3, 7}
    assert parse_pages(None) is None


def test_check_sources_statuses(make_cards, pptx_file, tmp_path):
    src = lambda q, page=None: {"file": "deck.pptx", "page": page, "quote": q}  # noqa: E731
    path = make_cards([
        basic("A?", "a", guid="1", source=src("seal the paracellular pathway", 1)),
        basic("B?", "b", guid="2", source=src("desmoglein and desmocollin", 3)),
        basic("C?", "c", guid="3", source=src("Connexin 43 is the major connexin of the heart")),
        basic("D?", "d", guid="4", source=src("Hemidesmosomes bind laminin")),
        basic("E?", "e", guid="5"),
        basic("F?", "f", guid="6", source={"file": "missing.pdf", "quote": "x"}),
        basic("G?", "g", guid="7", source=src("Speaker note 2", 2)),
    ])
    status = [r.status for r in check_sources(load(path))]
    assert status == ["ok", "wrong-page", "approximate", "not-found", "no-source", "file-missing", "ok"]
