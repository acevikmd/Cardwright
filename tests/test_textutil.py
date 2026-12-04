from cardwright.textutil import cloze_blanked, cloze_parts, normalize, render_field


def test_render_escapes_but_keeps_allowed_tags():
    assert render_field("pH < 7 & <b>acidic</b>") == "pH &lt; 7 &amp; <b>acidic</b>"
    assert render_field("H<sub>2</sub>O") == "H<sub>2</sub>O"
    assert render_field("<script>x</script>") == "&lt;script&gt;x&lt;/script&gt;"


def test_render_newlines_and_images():
    assert render_field("a\nb") == "a<br>b"
    assert render_field('<img src="k1-a.png">') == '<img src="k1-a.png">'


def test_cloze_parts_drops_hints():
    assert cloze_parts("{{c1::GLUT4::transporter}} and {{c2::insulin}}") == [(1, "GLUT4"), (2, "insulin")]
    assert "GLUT4" not in cloze_blanked("Uptake by {{c1::GLUT4}}")


def test_normalize_handles_case_quotes_and_hyphenation():
    assert normalize("Desmo-\nglein   “3”") == normalize('desmoglein "3"')
