#!/usr/bin/env python3
"""Quick self-check for photo/ leaf pools before running the full validator."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any


def emit(*args: object, **kwargs: Any) -> None:
    sep = kwargs.pop("sep", " ")
    end = kwargs.pop("end", "\n")
    stream = kwargs.pop("file", sys.stdout)
    stream.write(sep.join(str(a) for a in args) + end)

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from validate_photo_wildcards import check_line_lexical, read_active_lines  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Check photo/ leaf pools.")
    parser.add_argument("--dir", type=Path, required=True, help="Directory containing the pools to check")
    args = parser.parse_args()

    root = HERE.parent.parent  # wildcards/
    target = args.dir.resolve()
    if not target.exists():
        emit(f"FATAL: not found: {target}", file=sys.stderr)
        return 2

    errors = 0
    files = sorted(
        p for p in target.rglob("*.txt")
        if p.name.startswith(("ph_loc_", "ph_sh_"))
    )
    for p in files:
        rel = p.relative_to(root).as_posix()
        lines, _, enc = read_active_lines(p)
        for e in enc:
            emit(f"[ERROR] {e.file} [{e.code}] {e.message}")
            errors += 1
        expected = 24 if p.name.startswith("ph_loc_") else 20
        if len(lines) != expected:
            emit(f"[ERROR] {rel}: {len(lines)} active lines, expected {expected}")
            errors += 1
        seen: dict[str, int] = {}
        for lno, text in lines:
            if text in seen:
                emit(f"[ERROR] {rel}:{lno} duplicate of line {seen[text]}")
                errors += 1
            else:
                seen[text] = lno
            is_env = p.name.endswith("_env.txt")
            if p.name.startswith("ph_loc_") and p.name.endswith("_subj.txt"):
                subj_words = len(text.split())
                if subj_words < 14 or subj_words > 20:
                    emit(f"[ERROR] {rel}:{lno} [SUBJ_BUDGET] subject line has {subj_words} words (target 14-20)")
                    errors += 1
            first = text.split()[0] if text.split() else ""
            if text and text[0].isupper() and not (first.isupper() and len(first) > 1):
                emit(f"[ERROR] {rel}:{lno} [CASE] leaf line must start lowercase unless an acronym")
                errors += 1
            for issue in check_line_lexical(rel, lno, text, is_leaf=True, is_env=is_env):
                if issue.severity == "ERROR":
                    emit(f"[ERROR] {rel}:{lno} [{issue.code}] {issue.message}")
                    errors += 1
                elif issue.severity == "WARN":
                    emit(f"[WARN ] {rel}:{lno} [{issue.code}] {issue.message}")
        emit(f"[OK] {rel}: {len(lines)} lines")

    emit(f"\nSUMMARY: files={len(files)} errors={errors}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
