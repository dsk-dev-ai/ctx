"""Core bundling logic for ctx (zero-dependency, stdlib only)."""

import fnmatch
import os
import re
from pathlib import Path

# ---------------------------------------------------------------------------
# Ignore handling
# ---------------------------------------------------------------------------

DEFAULT_IGNORES = {
    ".git",
    ".hg",
    ".svn",
    "node_modules",
    "__pycache__",
    ".venv",
    "venv",
    ".tox",
    ".mypy_cache",
    ".pytest_cache",
    "dist",
    "build",
    ".eggs",
    ".idea",
    ".vscode",
}

EXTENSION_IGNORES = {
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".webp",
    ".ico",
    ".svg",
    ".bmp",
    ".ttf",
    ".otf",
    ".woff",
    ".woff2",
    ".eot",
    ".zip",
    ".gz",
    ".tar",
    ".bz2",
    ".xz",
    ".7z",
    ".rar",
    ".whl",
    ".mp3",
    ".mp4",
    ".avi",
    ".mov",
    ".pdf",
    ".doc",
    ".docx",
    ".pyc",
    ".pyo",
    ".so",
    ".dll",
    ".dylib",
    ".class",
    ".o",
    ".a",
}


class IgnoreMatcher:
    """Gitignore-style matcher for a directory tree (stdlib only)."""

    def __init__(self, root, extra=(), no_gitignore=False):
        self.root = Path(root)
        self.extra = list(extra)
        self.no_gitignore = no_gitignore
        self._patterns = []

    def load(self):
        self._patterns = []  # list of (negated, compiled fnmatch on relpath)
        if not self.no_gitignore:
            for gitignore in self._find_gitignores():
                self._parse_file(gitignore)
        for pat in self.extra:
            self._parse_pattern(pat)

    def _find_gitignores(self):
        # walk top-down so nested .gitignore files are honored
        result = []
        for root, dirs, files in os.walk(self.root):
            if ".gitignore" in files:
                result.append(Path(root) / ".gitignore")
            dirs[:] = [d for d in dirs if d not in DEFAULT_IGNORES]
        return result

    def _parse_file(self, path):
        try:
            text = path.read_text(errors="replace")
        except OSError:
            return
        base = path.parent
        for line in text.splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            self._parse_pattern(line, base)

    def _parse_pattern(self, pattern, base=None):
        negated = pattern.startswith("!")
        if negated:
            pattern = pattern[1:]
        pattern = pattern.lstrip("/")
        if pattern.endswith("/"):
            pattern = pattern.rstrip("/") or pattern
            self._patterns.append((negated, pattern, base))
            return
        # directory-only patterns (no slash) should match anywhere in tree
        self._patterns.append((negated, pattern, base))

    def _rel(self, p):
        return p.relative_to(self.root).as_posix()

    def ignored(self, p):
        """Return True if path p (absolute Path) should be excluded."""
        rel = self._rel(p)
        if p.is_dir():
            rel = rel + "/"
        matched = False
        for negated, pat, base in self._patterns:
            # determine the pattern's relative scope
            scope = self._rel(base) if base is not None else ""
            candidate = rel
            # match against the file relative to its local gitignore, and global
            candidates = [rel]
            if scope and rel.startswith(scope + "/"):
                candidates.append(rel[len(scope) :].lstrip("/"))
            for cand in candidates:
                if self._match(pat, cand, p.is_dir()):
                    matched = not negated
        return matched

    @staticmethod
    def _match(pat, rel, is_dir):
        # support leading slash anchoring, directory-only, and ** style
        rel = rel.rstrip("/")
        if is_dir:
            rel = rel + "/"
        if fnmatch.fnmatch(rel, pat):
            return True
        # git semantics: pattern without slash matches at any level
        if "/" not in pat:
            for part in rel.split("/"):
                if fnmatch.fnmatch(part, pat):
                    return True
        return False


# ---------------------------------------------------------------------------
# Language detection
# ---------------------------------------------------------------------------

LANG_BY_EXT = {
    ".py": "Python",
    ".pyi": "Python",
    ".js": "JavaScript",
    ".mjs": "JavaScript",
    ".cjs": "JavaScript",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".jsx": "JavaScript",
    ".go": "Go",
    ".rs": "Rust",
    ".rb": "Ruby",
    ".php": "PHP",
    ".java": "Java",
    ".kt": "Kotlin",
    ".kts": "Kotlin",
    ".swift": "Swift",
    ".dart": "Dart",
    ".c": "C",
    ".h": "C",
    ".cpp": "C++",
    ".cc": "C++",
    ".hpp": "C++",
    ".cxx": "C++",
    ".cs": "C#",
    ".sh": "Shell",
    ".bash": "Shell",
    ".zsh": "Shell",
    ".sql": "SQL",
    ".md": "Markdown",
    ".markdown": "Markdown",
    ".json": "JSON",
    ".toml": "TOML",
    ".yaml": "YAML",
    ".yml": "YAML",
    ".xml": "XML",
    ".html": "HTML",
    ".css": "CSS",
    ".scss": "SCSS",
    ".less": "LESS",
    ".lua": "Lua",
    ".pl": "Perl",
    ".r": "R",
    ".ex": "Elixir",
    ".exs": "Elixir",
    ".hs": "Haskell",
    ".scala": "Scala",
    ".clj": "Clojure",
    ".zig": "Zig",
    ".v": "V",
    ".nim": "Nim",
    ".erl": "Erlang",
    ".txt": "Text",
    ".ini": "INI",
    ".cfg": "Config",
    ".dockerignore": "Config",
    ".gitignore": "Config",
    ".gitattributes": "Config",
    ".env": "Env",
    ".editorconfig": "Config",
}


def detect_language(path, filename):
    base = os.path.basename(filename)
    if base == "Dockerfile":
        return "Dockerfile"
    ext = Path(filename).suffix.lower()
    if base == ".env":
        return "Env"
    return LANG_BY_EXT.get(ext)


def is_binary(path):
    """Heuristic: check for NUL bytes in the first chunk."""
    try:
        with open(path, "rb") as fh:
            chunk = fh.read(8192)
    except OSError:
        return True
    return b"\x00" in chunk


# ---------------------------------------------------------------------------
# Token / size counting
# ---------------------------------------------------------------------------

_WORD_RE = re.compile(r"\s+")


def estimate_tokens(text):
    """Rough token estimate (words + punctuation clusters)."""
    return max(1, len(_WORD_RE.split(text)))


def line_count(text):
    return text.count("\n") + (0 if text.endswith("\n") else bool(text))


# ---------------------------------------------------------------------------
# Scanning
# ---------------------------------------------------------------------------


class ScanResult:
    def __init__(self):
        self.files = []  # list of (Path, lang, size_bytes, relative)
        self.skipped = 0
        self.binary_skipped = 0


def scan(
    root, extra_ignore=(), no_gitignore=False, lang=None, include=None, max_files=None
):
    root = Path(root)
    ignores = IgnoreMatcher(root, extra=extra_ignore, no_gitignore=no_gitignore)
    ignores.load()
    result = ScanResult()

    lang_set = {l.lower() for l in (lang or [])}

    for dirpath, dirnames, filenames in os.walk(root):
        # prune default dirs
        dirnames[:] = [
            d
            for d in dirnames
            if d not in DEFAULT_IGNORES and not ignores.ignored(Path(dirpath) / d)
        ]
        filenames.sort()
        for fn in filenames:
            full = Path(dirpath) / fn
            rel = full.relative_to(root).as_posix()
            if ignores.ignored(full):
                result.skipped += 1
                continue
            if fn.strip() == "" or rel.startswith("."):
                pass
            ext = Path(fn).suffix.lower()
            if ext in EXTENSION_IGNORES:
                result.binary_skipped += 1
                continue
            if is_binary(full):
                result.binary_skipped += 1
                continue
            lng = detect_language(full, fn)
            if lang_set and lng and lng.lower() not in lang_set:
                result.skipped += 1
                continue
            if include:
                if not any(fnmatch.fnmatch(rel, pat) for pat in include) and not any(
                    fnmatch.fnmatch(os.path.basename(rel), pat) for pat in include
                ):
                    result.skipped += 1
                    continue
            try:
                size = full.stat().st_size
            except OSError:
                continue
            result.files.append((full, lng, size, rel))
            if max_files and len(result.files) >= max_files:
                return result
    # deterministic: sort by relative path, alphabetical
    result.files.sort(key=lambda f: f[3])
    return result


# ---------------------------------------------------------------------------
# Bundling
# ---------------------------------------------------------------------------


def bundle(scan_result, root, title=None, headers=True, max_bytes_per_file=None):
    """Render the scanned files into a single markdown string."""
    root = Path(root)
    title = title or root.name
    lines = []
    if headers:
        lines.append(f"# {title}")
        lines.append("")
        lines.append(f"_{len(scan_result.files)} files bundled by ctx_")
        lines.append("")
        lines.append("## File index")
        lines.append("")
        for _, lng, size, rel in scan_result.files:
            lang_tag = f" ({lng})" if lng else ""
            lines.append(f"- `{rel}`{lang_tag} — {_human_size(size)}")
        lines.append("")
        lines.append("---")
        lines.append("")

    for full, lng, _, rel in scan_result.files:
        try:
            text = full.read_text(errors="replace")
        except OSError:
            continue
        if (
            max_bytes_per_file
            and len(text.encode("utf-8", "replace")) > max_bytes_per_file
        ):
            lines.append(f"\n## {rel}")
            lines.append("\n_(file exceeds size limit, skipped)_")
            continue
        lines.append(f"\n## {rel}")
        if lng:
            lines.append("")
            lines.append("```" + lng.lower())
            lines.append(text.rstrip("\n"))
            if not text.endswith("\n"):
                lines.append("")
            lines.append("```")
        else:
            lines.append("")
            lines.append(text.rstrip("\n"))
        lines.append("")

    body = "\n".join(lines)
    # trailing cleanup
    return body.rstrip() + "\n"


def _human_size(n):
    if n < 1024:
        return f"{n}B"
    if n < 1024 * 1024:
        return f"{n / 1024:.1f}KB"
    return f"{n / (1024 * 1024):.1f}MB"
