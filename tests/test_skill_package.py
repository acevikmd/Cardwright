"""The skill folder must stay valid for Claude Code, claude.ai uploads and the plugin marketplace."""

import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL_DIR = os.path.join(ROOT, "skills", "cardwright")
ALLOWED_KEYS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}


def _front_matter():
    text = open(os.path.join(SKILL_DIR, "SKILL.md"), encoding="utf-8").read()
    m = re.match(r"---\n(.*?)\n---\n", text, re.DOTALL)
    assert m, "SKILL.md must start with YAML front matter"
    fields = {}
    for line in m.group(1).splitlines():
        key, _, value = line.partition(":")
        fields[key.strip()] = value.strip().strip('"')
    return fields, text


def test_front_matter_is_upload_safe():
    fields, _ = _front_matter()
    assert set(fields) <= ALLOWED_KEYS
    assert re.fullmatch(r"[a-z0-9-]{1,64}", fields["name"])
    assert "claude" not in fields["name"] and "anthropic" not in fields["name"]
    assert fields["name"] == os.path.basename(SKILL_DIR)
    # claude.ai has documented a 200-character limit; stay under it.
    assert 0 < len(fields["description"]) <= 200
    assert "<" not in fields["description"]


def test_referenced_files_exist():
    _, text = _front_matter()
    for ref in set(re.findall(r"`(references/[\w/*.-]+\.md)`", text)):
        if "*" in ref:
            continue
        assert os.path.isfile(os.path.join(SKILL_DIR, ref)), ref


def test_skill_is_concise():
    _, text = _front_matter()
    assert len(text.splitlines()) < 200, "keep SKILL.md short; move detail into references/"


def test_plugin_manifests_agree():
    market = json.load(open(os.path.join(ROOT, ".claude-plugin", "marketplace.json")))
    plugin = json.load(open(os.path.join(ROOT, ".claude-plugin", "plugin.json")))
    assert market["plugins"][0]["name"] == plugin["name"] == "cardwright"
    assert market["plugins"][0]["source"] == "./"
    from cardwright import __version__

    assert plugin["version"] == __version__
    pyproject = open(os.path.join(ROOT, "pyproject.toml")).read()
    assert 'version = "%s"' % __version__ in pyproject


def test_examples_pass_all_checks():
    from cardwright.cardsfile import load
    from cardwright.lint import lint
    from cardwright.profile import load_profile
    from cardwright.sources import check_sources

    examples = os.path.join(ROOT, "examples")
    found = 0
    for name in sorted(os.listdir(examples)):
        path = os.path.join(examples, name, "cards.json")
        if not os.path.isfile(path):
            continue
        found += 1
        cards = load(path)
        profile = load_profile(None, search_from=os.path.join(ROOT, "profiles", "x"))
        assert [str(f) for f in lint(cards, profile) if f.severity == "error"] == []
        assert [str(r) for r in check_sources(cards) if r.status != "ok"] == [], name
    assert found >= 1
