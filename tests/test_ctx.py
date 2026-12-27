"""Tests for ctx (zero-dependency project bundler)."""

import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from ctx.core import (
    IgnoreMatcher,
    bundle,
    detect_language,
    estimate_tokens,
    is_binary,
    line_count,
    scan,
)


def _make_project(tree):
    tmp = tempfile.mkdtemp()
    root = Path(tmp)
    for rel, content in tree.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        if content is not None:
            p.write_text(content, encoding="utf-8")
    return root


def test_scan_basic():
    root = _make_project(
        {
            "main.py": "import os\nprint('hi')\n",
            "util.py": "x = 1\n",
            "README.md": "# Hi\n",
        }
    )
    result = scan(root)
    rels = {f[3] for f in result.files}
    assert "main.py" in rels
    assert "util.py" in rels
    assert "README.md" in rels


def test_scan_skips_default_ignores():
    root = _make_project(
        {
            "app.py": "print(1)\n",
            "node_modules/pkg.js": "x=1\n",
            "__pycache__/cache.pyc": None,
        }
    )
    result = scan(root)
    rels = {f[3] for f in result.files}
    assert "app.py" in rels
    assert "node_modules/pkg.js" not in rels
    assert "__pycache__/cache.pyc" not in rels


def test_scan_respects_gitignore():
    root = _make_project(
        {
            "app.py": "print(1)\n",
            "secret.env": "API_KEY=123\n",
            ".gitignore": "*.env\n",
        }
    )
    result = scan(root)
    rels = {f[3] for f in result.files}
    assert "app.py" in rels
    assert "secret.env" not in rels


def test_scan_no_gitignore_flag():
    root = _make_project(
        {
            "app.py": "print(1)\n",
            "secret.env": "API_KEY=123\n",
            ".gitignore": "*.env\n",
        }
    )
    result = scan(root, no_gitignore=True)
    rels = {f[3] for f in result.files}
    assert "secret.env" in rels


def test_scan_lang_filter():
    root = _make_project(
        {
            "a.py": "print(1)\n",
            "b.go": "package main\n",
        }
    )
    result = scan(root, lang=["python"])
    rels = {f[3] for f in result.files}
    assert "a.py" in rels
    assert "b.go" not in rels


def test_detect_language():
    assert detect_language("x.py", "x.py") == "Python"
    assert detect_language("x.go", "x.go") == "Go"
    assert detect_language("x.unknown", "x.unknown") is None


def test_ignore_matcher(tmp_path):
    (tmp_path / ".gitignore").write_text("build/\n*.tmp\n!keep.tmp\n")
    m = IgnoreMatcher(tmp_path)
    m.load()
    assert m.ignored(tmp_path / "build")
    assert m.ignored(tmp_path / "build" / "x.py")
    assert m.ignored(tmp_path / "x.tmp")
    assert not m.ignored(tmp_path / "a.py")
    assert not m.ignored(tmp_path / "keep.tmp")


def test_is_binary(tmp_path):
    b = tmp_path / "img.bin"
    b.write_bytes(b"\x00\x01\x02")
    assert is_binary(b)
    t = tmp_path / "text.txt"
    t.write_bytes(b"hello world\n")
    assert not is_binary(t)


def test_estimate_tokens():
    assert estimate_tokens("hello world") == 2
    assert estimate_tokens("") == 1


def test_line_count():
    assert line_count("a\nb\n") == 2
    assert line_count("a\nb") == 2
    assert line_count("a") == 1


def test_bundle_contains_files_and_index():
    root = _make_project(
        {
            "main.py": "print('hi')\n",
            "util.py": "def f():\n    return 1\n",
        }
    )
    result = scan(root)
    text = bundle(result, root, title="demo")
    assert "# demo" in text
    assert "## File index" in text
    assert "## main.py" in text
    assert "## util.py" in text
    assert "```python" in text
    assert "print('hi')" in text


def test_bundle_no_header():
    root = _make_project({"a.txt": "content\n"})
    result = scan(root)
    text = bundle(result, root, headers=False)
    assert "## File index" not in text
