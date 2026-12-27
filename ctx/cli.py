"""ctx CLI - pack any project into one file for your AI/LLM context (zero deps)."""

import argparse
import os
import sys
from pathlib import Path

from ctx import __version__
from ctx.core import (
    bundle,
    estimate_tokens,
    line_count,
    scan,
)


def build_parser():
    p = argparse.ArgumentParser(
        prog="ctx",
        description="Pack any project into a single file for your AI/LLM context. Zero dependencies.",
    )
    p.add_argument("path", nargs="?", default=".", help="folder to bundle (default: .)")
    p.add_argument(
        "-o", "--output", help="write bundle to this file (default: <name>.ctx.md)"
    )
    p.add_argument(
        "--no-header", action="store_true", help="omit the title + file index header"
    )
    p.add_argument(
        "-x",
        "--exclude",
        action="append",
        default=[],
        help="extra gitignore-style path to exclude (repeatable)",
    )
    p.add_argument(
        "--no-gitignore", action="store_true", help="ignore .gitignore files"
    )
    p.add_argument(
        "--lang", action="append", default=[], help="only these languages (repeatable)"
    )
    p.add_argument(
        "--include",
        action="append",
        default=[],
        help="only these file globs (repeatable)",
    )
    p.add_argument("--max-files", type=int, help="cap the number of files bundled")
    p.add_argument(
        "--clipboard", action="store_true", help="copy the bundle to the clipboard"
    )
    p.add_argument("--stdout", action="store_true", help="print the bundle to stdout")
    p.add_argument(
        "--files", action="store_true", help="list the files that would be bundled"
    )
    p.add_argument(
        "--stats", action="store_true", help="print a summary of files/lang/size only"
    )
    p.add_argument("--version", action="version", version=f"ctx {__version__}")
    return p


def _root(path):
    return Path(path).resolve()


def _copy(text):
    import subprocess

    try:
        if sys.platform == "darwin":
            subprocess.run(["pbcopy"], input=text.encode(), check=False)
        elif os.name == "nt":
            import ctypes

            ctypes.windll.user32.OpenClipboard(0)
            ctypes.windll.user32.EmptyClipboard()
            ctypes.windll.user32.SetClipboardData(13, ctypes.c_wchar_p(text))
            ctypes.windll.user32.CloseClipboard()
        else:
            for cmd in (["xclip", "-selection", "clipboard"], ["xsel", "-b"]):
                try:
                    subprocess.run(cmd, input=text.encode(), check=False)
                    break
                except FileNotFoundError:
                    continue
    except Exception:
        return False
    return True


def cmd_bundle(args, result, root):
    print(
        f"\n  {len(result.files)} files  ·  {result.binary_skipped} binary skipped  ·  {result.skipped} ignored",
        file=sys.stderr,
    )
    if not result.files:
        print("  nothing to bundle", file=sys.stderr)
        sys.exit(1)
    text = bundle(result, root, title=root.name, headers=not args.no_header)
    tokens = estimate_tokens(text)
    total_lines = line_count(text)
    print(f"  ~{tokens:,} tokens  ·  {total_lines:,} lines", file=sys.stderr)

    if args.stdout:
        sys.stdout.write(text)
        return
    if args.clipboard and _copy(text):
        print("  ✓ copied to clipboard", file=sys.stderr)
        return
    out_path = args.output or f"{root.name}.ctx.md"
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(text)
    print(f"  ✓ wrote {os.path.abspath(out_path)}", file=sys.stderr)


def cmd_files(result):
    for _, lng, _, rel in result.files:
        tag = f" [{lng}]" if lng else ""
        print(f"  {rel}{tag}")


def cmd_stats(result):
    total_bytes = sum(f[2] for f in result.files)
    print(f"  Files:   {len(result.files)}")
    print(f"  Bytes:   {total_bytes:,}")
    langs = {}
    for _, lng, _, _ in result.files:
        langs[lng or "?"] = langs.get(lng or "?", 0) + 1
    print("  By language:")
    for name, count in sorted(langs.items(), key=lambda kv: -kv[1]):
        print(f"    {name:<14} {count}")


def main(argv=None):
    args = build_parser().parse_args(argv)
    root = _root(args.path)
    if not root.is_dir():
        print(f"✗ {args.path} is not a directory", file=sys.stderr)
        sys.exit(1)

    result = scan(
        root,
        extra_ignore=args.exclude or [],
        no_gitignore=args.no_gitignore,
        lang=args.lang or [],
        include=args.include or [],
        max_files=args.max_files,
    )

    if args.files:
        cmd_files(result)
    elif args.stats:
        cmd_stats(result)
    else:
        cmd_bundle(args, result, root)
    return 0


if __name__ == "__main__":
    sys.exit(main())
