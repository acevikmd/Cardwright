import pytest
from cardwright.profile import load_profile


def test_defaults_without_profile(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    p = load_profile()
    assert p.priority_tag == "past-exam" and p.path is None


def test_reads_front_matter_next_to_cards(tmp_path):
    (tmp_path / "cardwright.profile.md").write_text(
        '+++\nlanguage = "tr"\npriority_tag = "cikmis"\nmax_answer_chars = 120\nrestrict_tags = true\n+++\n\n# Rules\nWrite in Turkish.\n',
        encoding="utf-8")
    p = load_profile(search_from=str(tmp_path / "cards.json"))
    assert (p.language, p.priority_tag, p.max_answer_chars, p.restrict_tags) == ("tr", "cikmis", 120, True)
    assert "cikmis" in p.tag_whitelist() and "leech" in p.tag_whitelist()


def test_rejects_wrong_types(tmp_path):
    f = tmp_path / "p.md"
    f.write_text('+++\nmax_answer_chars = "long"\n+++\n')
    with pytest.raises(ValueError):
        load_profile(str(f))


def test_simple_toml_fallback_matches_tomllib():
    from cardwright.profile import _simple_toml

    block = 'language = "tr"  # card language\nmax_answer_chars = 120\nrestrict_tags = true\nallowed_tags = ["a", "b"]\n# comment'
    assert _simple_toml(block) == {"language": "tr", "max_answer_chars": 120, "restrict_tags": True,
                                   "allowed_tags": ["a", "b"]}
