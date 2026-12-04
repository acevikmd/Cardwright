import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

from check_repo_hygiene import check  # noqa: E402


def test_blocks_private_material(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    files = {
        "lecture.pdf": "x", "deck.apkg": "x", "cardwright.profile.md": "x", "me.local.md": "x",
        "private/notes.md": "x", "keys.md": "token sk-ant-api03-" + "a" * 30,
        "mail.md": "write to someone@university.edu", "ok.md": "contact: dev@example.com",
        "tests/fixtures/sample.pdf": "x",
    }
    for name, content in files.items():
        os.makedirs(os.path.dirname(name) or ".", exist_ok=True)
        open(name, "w").write(content)
    problems = "\n".join(check(list(files)))
    for bad in ("lecture.pdf", "deck.apkg", "cardwright.profile.md", "me.local.md", "private/notes.md",
                "keys.md", "mail.md"):
        assert bad in problems
    assert "ok.md" not in problems and "tests/fixtures/sample.pdf" not in problems


def test_this_repository_is_clean():
    result = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "check_repo_hygiene.py")],
                            cwd=ROOT, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout
