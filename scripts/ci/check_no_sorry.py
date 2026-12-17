#!/usr/bin/env python3
"""Fail if `sorry` or `admit` appears in Lean source code (outside comments and strings).

Usage: python3 scripts/ci/check_no_sorry.py <file-or-dir> [...]
Comments (`-- ...` and nested `/- ... -/`, including doc comments) and string literals
are stripped before searching, so the words may still appear in documentation.
"""
import re
import sys
from pathlib import Path

WORD = re.compile(r"(?<![\w.'])(sorry|admit)(?![\w'])")


def strip(src: str) -> str:
    out, i, depth, n = [], 0, 0, len(src)
    while i < n:
        if depth:
            if src.startswith("/-", i):
                depth += 1; i += 2
            elif src.startswith("-/", i):
                depth -= 1; i += 2
            else:
                out.append("\n" if src[i] == "\n" else " "); i += 1
        elif src.startswith("/-", i):
            depth = 1; i += 2
        elif src.startswith("--", i):
            while i < n and src[i] != "\n":
                i += 1
        elif src[i] == '"':
            i += 1
            while i < n and src[i] != '"':
                i += 2 if src[i] == "\\" else 1
            i += 1
        else:
            out.append(src[i]); i += 1
    return "".join(out)


def main(paths: list[str]) -> int:
    files = []
    for p in map(Path, paths):
        files.extend(sorted(p.rglob("*.lean")) if p.is_dir() else [p])
    if not files:
        print("no Lean files found", file=sys.stderr)
        return 2
    bad = 0
    for f in files:
        for ln, line in enumerate(strip(f.read_text(encoding="utf-8")).splitlines(), 1):
            m = WORD.search(line)
            if m:
                print(f"{f}:{ln}: `{m.group(1)}` in source: {line.strip()}")
                bad += 1
    print(f"checked {len(files)} files: {'FAIL' if bad else 'OK'} ({bad} hits)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:] or ["scripts/physics/PhysicsSeed", "scripts/physics/PhysicsSeed.lean"]))
