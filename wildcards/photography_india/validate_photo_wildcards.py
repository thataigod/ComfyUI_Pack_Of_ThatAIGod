#!/usr/bin/env python3
"""Pre-flight validator and simulator for the ComfyUI wildcards/photography_india/ library."""

from __future__ import annotations

import argparse
import json
import random
import re
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any


def emit(*args: object, **kwargs: Any) -> None:
    sep = kwargs.pop("sep", " ")
    end = kwargs.pop("end", "\n")
    stream = kwargs.pop("file", sys.stdout)
    stream.write(sep.join(str(a) for a in args) + end)

# Reader tag syntax: letters, digits, underscore, hyphen, slash, backslash, dot, space
TAG_RE = re.compile(r"__([A-Za-z0-9_./\\ -]+?)__")
ROUTER_LINE_RE = re.compile(r"^__([A-Za-z0-9_./\\ -]+)__$")
INNER_CHOICE_RE = re.compile(r"\{([^{}]+)\}")

# Slot 2 (*_env.txt) approved opening prepositions / participial locatives
ENV_PREFIX_RE = re.compile(
    r"^(?:inside|along|on|in|at|beside|across|beneath|outside|overlooking|near|"
    r"under|between|against|around|through|above|within|before|behind|amid|"
    r"resting\s+on|set\s+on|arranged\s+on|perched\s+on|standing\s+on)\b",
    re.IGNORECASE,
)

# Lexical hard-bans
BRAND_RE = re.compile(
    r"\b(?:canon|nikon|sony|leica|fuji|fujifilm|hasselblad|olympus|lumix|"
    r"panasonic|pentax|ricoh|zeiss|sigma|tamron|voigtlander|kodak|ilford|"
    r"iphone|gopro|dji|mamiya|rolleiflex)\b",
    re.IGNORECASE,
)
GEAR_RE = re.compile(
    r"\b(?:camera|cameras|lens|lenses|tripod|tripods|monopod|reflector|"
    r"reflectors|softbox|softboxes|strobe|strobes|housing|drone|drones|"
    r"gimbal|gimbals|teleconverter|nd\s+filter|polarizer|light\s+stand|"
    r"speedlight|viewfinder)\b",
    re.IGNORECASE,
)
FAKE_EXIF_RE = re.compile(
    r"(?:\bshot\s+on\b|\bcaptured\s+with\b|\btaken\s+with\b|\bexif\b|"
    r"\bshutter\s+speed\s*:|\baperture\s*:|\bfocal\s+length\s*:|"
    r"\biso\s*:\s*\d+|\bmetadata\s*:|"
    r"\b\d{2,3}mm\s*,\s*f/\d+(?:\.\d+)?\s*,\s*1/\d+s?\s*,\s*iso\s*\d+\b)",
    re.IGNORECASE,
)
ASPECT_RE = re.compile(
    r"(?:\bphotograph\s+is\s+taken\s+in\s+a\b|\blandscape\s+orientation\b|"
    r"\bportrait\s+orientation\b|\baspect\s+ratio\b|\bhorizontal\s+composition\b|"
    r"\bvertical\s+composition\b|\bpanoramic\s+composition\b|\bsquare\s+composition\b|"
    r"\bvertical\s+frame\b|\bhorizontal\s+frame\b|\bvertical\s+framing\b|"
    r"\bhorizontal\s+framing\b|\bwidescreen\b|"
    r"(?<![0-9:])(?:16:9|4:5|3:2|2:3|9:16|1:1|21:9)(?![0-9:]))",
    re.IGNORECASE,
)
MONO_HUE_RE = re.compile(
    r"\b(?:blue|teal|cyan|azure|indigo|sapphire|navy|turquoise|aquamarine)\b",
    re.IGNORECASE,
)
AERIAL_BAD_RE = re.compile(
    r"\b(?:2-second|2s\s+exposure|vertical\s+panorama|panorama|vertical\s+format)\b",
    re.IGNORECASE,
)
ARCH_INTERIOR_RE = re.compile(r"\b(?:inside|interior)\b", re.IGNORECASE)
SLOP_RE = re.compile(
    r"\b(?:8k|4k|uhd|masterpiece|hdr|hyperrealistic|unreal\s+engine|"
    r"octane\s+render|octane|trending\s+on\s+artstation)\b",
    re.IGNORECASE,
)
MINOR_HARD_RE = re.compile(
    r"\b(?:child|children|kid|kids|boy|boys|girl|girls|teen|teens|teenager|"
    r"teenagers|toddler|toddlers|infant|infants|schoolboy|schoolgirl|"
    r"underage|preteen|adolescent|youth|youths|(?:underage|young)\s+minor)\b",
    re.IGNORECASE,
)
BABY_RE = re.compile(r"\b(?:baby|babies)\b", re.IGNORECASE)
BABY_ALLOW_RE = re.compile(
    r"\bbaby\s+(?:spinach|corn|potatoes|carrots|bok\s+choy|eggplant|greens|tomatoes)\b",
    re.IGNORECASE,
)
MINOR_WORD_RE = re.compile(r"\bminor\b", re.IGNORECASE)
MINOR_SAFE_RE = re.compile(
    r"\bminor\s+(?:detail|details|imperfection|imperfections|wear|scratch|"
    r"scratches|flaw|flaws|blemish|blemishes|crack|cracks|repair|repairs|"
    r"variation|variations|motion|blur|grain|damage|stain|stains|shift|crease|creases)\b",
    re.IGNORECASE,
)

# Warnings
FLASH_WARN_RE = re.compile(r"\bflash\b", re.IGNORECASE)
NEG_LEAK_RE = re.compile(
    r"\b(?:no\s+(?:blur|people|text|watermark|artifacts|distortion|noise|clouds)|"
    r"without\s+(?:artifacts|distortion|blur|watermark|text|people)|"
    r"avoid\s+\w+|bad\s+anatomy|deformed|ugly|blurry|watermark)\b",
    re.IGNORECASE,
)


@dataclass
class Issue:
    severity: str  # "ERROR", "WARN", "INFO"
    file: str
    line: int | None
    code: str
    message: str


def read_active_lines(path: Path) -> tuple[list[tuple[int, str]], list[tuple[int, str]], list[Issue]]:
    """Return (active_lines, directive_comments, encoding_issues)."""
    issues: list[Issue] = []
    active: list[tuple[int, str]] = []
    directives: list[tuple[int, str]] = []
    try:
        text = path.read_text(encoding="utf-8-sig")
    except Exception as exc:
        issues.append(Issue("ERROR", path.as_posix(), None, "ENCODING", f"Failed UTF-8 read: {exc}"))
        return active, directives, issues

    for idx, raw in enumerate(text.splitlines(), start=1):
        stripped = raw.strip()
        if not stripped:
            continue
        if stripped.startswith("#@"):
            directives.append((idx, stripped))
            continue
        if stripped.startswith("#"):
            continue
        active.append((idx, stripped))
    return active, directives, issues


def normalize_tag(tag: str) -> str:
    norm = tag.strip().replace("\\", "/")
    if norm.lower().endswith(".txt"):
        norm = norm[:-4]
    return norm


def build_repo_index(root: Path) -> tuple[dict[str, Path], dict[str, list[Path]]]:
    """Index all .txt files under wildcards/ mirroring reader resolution."""
    by_rel: dict[str, Path] = {}
    by_base: dict[str, list[Path]] = defaultdict(list)
    all_txts = sorted(root.rglob("*.txt"), key=lambda p: p.relative_to(root).as_posix())
    for p in all_txts:
        rel_no_ext = p.relative_to(root).with_suffix("").as_posix()
        by_rel[rel_no_ext] = p
        by_base[p.stem].append(p)
    return by_rel, by_base


def resolve_tag(tag: str, by_rel: dict[str, Path], by_base: dict[str, list[Path]]) -> Path | None:
    norm = normalize_tag(tag)
    if norm in by_rel:
        return by_rel[norm]
    if "/" not in norm and norm in by_base:
        return by_base[norm][0]
    return None


def check_choices_and_tags_inside(line: str) -> tuple[list[str], int]:
    """Validate brace balance, empty options, tag-inside-choice, and count choice groups."""
    errors: list[str] = []
    depth = 0
    choice_groups = 0
    i = 0
    n = len(line)
    # Track tag spans
    tag_starts = {m.start() for m in TAG_RE.finditer(line)}

    while i < n:
        if i in tag_starts and depth > 0:
            errors.append("Wildcard __tag__ inside inline choice {...} burns draws and resolves early")
        ch = line[i]
        if ch == "{":
            depth += 1
            choice_groups += 1
            if i + 1 < n and line[i + 1] in ("|", "}"):
                errors.append("Empty option at start of inline choice {...}")
        elif ch == "}":
            depth -= 1
            if depth < 0:
                errors.append("Unmatched closing '}' in inline choice")
                depth = 0
            if i - 1 >= 0 and line[i - 1] == "|":
                errors.append("Empty option at end of inline choice {...}")
        elif ch == "|" and depth > 0:
            if i + 1 < n and line[i + 1] == "|":
                errors.append("Empty '||' option inside inline choice")
        i += 1

    if depth != 0:
        errors.append("Unclosed '{' in inline choice")
    return errors, choice_groups


def check_line_lexical(rel_str: str, line_no: int, line: str, *, is_leaf: bool, is_env: bool) -> list[Issue]:
    issues: list[Issue] = []

    if any(ord(ch) > 127 for ch in line):
        issues.append(Issue("ERROR", rel_str, line_no, "NON_ASCII", "Non-ASCII character found"))

    # Stray __ outside valid tags
    stripped_tags = TAG_RE.sub("", line)
    if "__" in stripped_tags:
        issues.append(Issue("ERROR", rel_str, line_no, "STRAY_UNDERSCORE", "Stray literal '__' outside valid tag"))

    # Choice checks
    choice_errs, choice_count = check_choices_and_tags_inside(line)
    for ce in choice_errs:
        issues.append(Issue("ERROR", rel_str, line_no, "CHOICE_SYNTAX", ce))
    if choice_count > 100:
        issues.append(Issue("ERROR", rel_str, line_no, "CHOICE_CAP", f"{choice_count} choice groups exceed 100-iteration cap"))
    elif choice_count > 50:
        issues.append(Issue("WARN", rel_str, line_no, "CHOICE_HIGH", f"{choice_count} choice groups (>50 warning threshold)"))
    if choice_count > 1:
        issues.append(Issue("ERROR", rel_str, line_no, "CHOICE_MAX", f"{choice_count} inline choice groups (max 1 per line)"))

    # Punctuation contract on leaf pools
    if is_leaf:
        if line.startswith(",") or line.endswith(",") or line.endswith("."):
            issues.append(Issue("ERROR", rel_str, line_no, "PUNCTUATION", "Leaf line must not have leading/trailing comma or terminal period"))
    if "  " in line:
        issues.append(Issue("WARN", rel_str, line_no, "DOUBLE_SPACE", "Contains consecutive spaces"))

    # Slot 2 (*_env.txt) grammatical check
    if is_env:
        if "{" in line or "}" in line:
            issues.append(Issue("ERROR", rel_str, line_no, "ENV_CHOICE", "Inline choices are not allowed in *_env.txt lines"))
        probe = line.lstrip("{").split("|", 1)[0].strip()
        if not ENV_PREFIX_RE.match(probe):
            issues.append(Issue("ERROR", rel_str, line_no, "ENV_GRAMMAR", f"Setting line must begin with a locative preposition: '{probe[:32]}'"))
        env_words = len(line.split())
        if env_words < 10 or env_words > 15:
            issues.append(Issue("ERROR", rel_str, line_no, "ENV_BUDGET", f"Setting line has {env_words} words (target 10-15)"))

    # Lexical hard-bans
    for regex, code, label in (
        (BRAND_RE, "BAN_BRAND", "Banned brand/model"),
        (GEAR_RE, "BAN_GEAR", "Banned gear noun"),
        (FAKE_EXIF_RE, "BAN_EXIF", "Fake EXIF-style string"),
        (ASPECT_RE, "BAN_ASPECT", "Banned orientation/aspect phrase"),
        (SLOP_RE, "BAN_SLOP", "Banned slop buzzword"),
        (MINOR_HARD_RE, "BAN_MINOR", "Underage/minor term (adult-only SFW)"),
    ):
        for m in regex.finditer(line):
            issues.append(Issue("ERROR", rel_str, line_no, code, f"{label}: '{m.group(0)}'"))

    for m in re.finditer(r"\bf/(\d+(?:\.\d+)?)", line):
        if float(m.group(1)) > 11:
            issues.append(Issue("ERROR", rel_str, line_no, "APERTURE_RANGE", f"Aperture f/{m.group(1)} exceeds f/11 contract"))

    # Context-aware baby check
    if BABY_RE.search(line) and not BABY_ALLOW_RE.search(line):
        issues.append(Issue("ERROR", rel_str, line_no, "BAN_MINOR", "Underage term 'baby/babies' outside culinary allowlist"))

    # Context-aware 'minor' warning
    if MINOR_WORD_RE.search(line) and not MINOR_SAFE_RE.search(line):
        issues.append(Issue("WARN", rel_str, line_no, "WARN_MINOR_WORD", "Bare word 'minor' — confirm inanimate meaning, not underage person"))

    # Soft warnings
    if FLASH_WARN_RE.search(line):
        issues.append(Issue("WARN", rel_str, line_no, "WARN_FLASH", "Contains 'flash' — verify as lighting quality during render QA"))
    for m in NEG_LEAK_RE.finditer(line):
        issues.append(Issue("WARN", rel_str, line_no, "WARN_NEG_LEAK", f"Possible negative-prompt phrasing: '{m.group(0)}'"))

    return issues


def audit_manifest_imports(
    root: Path, manifest: dict, enforce_active: bool
) -> tuple[set[Path], set[Path], list[Issue], list[str]]:
    """Audit external files listed in photo_shared_imports.json."""
    active_paths: set[Path] = set()
    all_manifest_paths: set[Path] = set()
    issues: list[Issue] = []
    report_lines: list[str] = []

    for entry in manifest.get("imports", []):
        rel = entry["path"]
        slot = entry.get("slot", "reference")
        status = entry.get("status", "audit_pending")
        p = root / rel
        all_manifest_paths.add(p)
        if status == "active":
            active_paths.add(p)

        if not p.exists():
            sev = "ERROR" if status == "active" else "WARN"
            issues.append(Issue(sev, rel, None, "IMPORT_MISSING", f"Manifest import not found ({status})"))
            report_lines.append(f"  [MISSING] {rel} (status={status}, slot={slot})")
            continue

        lines, directives, enc_issues = read_active_lines(p)
        file_issues: list[Issue] = list(enc_issues)
        for d_line, _ in directives:
            file_issues.append(Issue("ERROR", rel, d_line, "DIRECTIVE", "Contains #@ directive comment"))
        for lno, text in lines:
            file_issues.extend(check_line_lexical(rel, lno, text, is_leaf=True, is_env=False))

        err_cnt = sum(1 for i in file_issues if i.severity == "ERROR")
        warn_cnt = sum(1 for i in file_issues if i.severity == "WARN")
        sample = lines[0][1][:72] if lines else "<empty>"
        verdict = "CLEAN" if err_cnt == 0 else f"{err_cnt} CONTRACT VIOLATIONS"
        report_lines.append(
            f"  [{status.upper():14s}] {rel} | slot={slot:9s} | lines={len(lines):3d} | "
            f"err={err_cnt:2d} warn={warn_cnt:2d} | {verdict}\n"
            f"                   sample: {sample}"
        )

        # Only promote to global hard errors if active (and enforcing)
        if status == "active" and enforce_active:
            issues.extend(file_issues)
        else:
            for fi in file_issues:
                # Downgrade audit_pending/reference_only findings to INFO in report
                issues.append(Issue("INFO", fi.file, fi.line, f"AUDIT_{fi.code}", fi.message))

    return active_paths, all_manifest_paths, issues, report_lines


def simulate_prompt(
    start_path: Path,
    root: Path,
    by_rel: dict[str, Path],
    by_base: dict[str, list[Path]],
    cache_lines: dict[Path, list[str]],
    rng: random.Random,
) -> tuple[str | None, int, int, str | None]:
    """Deterministic simulation mirroring reader pass & choice limits."""
    start_rel = start_path.relative_to(root).with_suffix("").as_posix()
    text = f"__{start_rel}__"
    passes = 0

    while True:
        matches = sorted(set(TAG_RE.findall(text)))
        if not matches:
            break
        passes += 1
        if passes > 50:
            return None, passes, 0, "Exceeded 50 wildcard resolution passes"
        raw_tag = matches[0]
        target = resolve_tag(raw_tag, by_rel, by_base)
        if target is None:
            return None, passes, 0, f"Unresolved tag: __{raw_tag}__"
        pool = cache_lines.get(target, [])
        if not pool:
            return None, passes, 0, f"Empty pool during simulation: {target.relative_to(root).as_posix()}"
        choice = rng.choice(sorted(pool))
        text = text.replace(f"__{raw_tag}__", choice, 1)

    choice_iters = 0
    while True:
        m = INNER_CHOICE_RE.search(text)
        if not m:
            break
        choice_iters += 1
        if choice_iters > 100:
            return None, passes, choice_iters, "Exceeded 100 inline-choice expansion iterations"
        opts = [o for o in m.group(1).split("|") if o != ""]
        picked = rng.choice(opts) if opts else ""
        text = text[: m.start()] + picked + text[m.end() :]

    if "{" in text or "}" in text:
        return None, passes, choice_iters, "Unresolved braces remained after choice expansion"
    return text, passes, choice_iters, None


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate wildcards/photography_india/ library.")
    parser.add_argument("--root", type=Path, required=True, help="Path to wildcards/ root directory")
    parser.add_argument("--photo-dir", type=str, default="photography_india", help="Subfolder name under root (default: photography_india)")
    parser.add_argument("--manifest", type=Path, default=None, help="Path to photo_shared_imports.json")
    parser.add_argument("--stage", choices=["skeleton", "full"], default="skeleton")
    parser.add_argument("--audit-imports-only", action="store_true", help="Audit photo_shared_imports.json only and exit")
    parser.add_argument("--samples", type=int, default=20, help="Simulated prompts per entry router in full stage")
    parser.add_argument("--seed", type=int, default=42, help="Seed for Deterministic simulator")
    args = parser.parse_args()

    root: Path = args.root.resolve()
    photo_root = (root / args.photo_dir).resolve()
    manifest_path = args.manifest.resolve() if args.manifest else (photo_root / "photo_shared_imports.json")

    if not root.exists():
        emit(f"FATAL: root does not exist: {root}", file=sys.stderr)
        return 2
    if not manifest_path.exists():
        emit(f"FATAL: manifest not found: {manifest_path}", file=sys.stderr)
        return 2

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    active_imports, _, import_issues, import_report = audit_manifest_imports(
        root, manifest, enforce_active=not args.audit_imports_only
    )

    emit("=== SHARED IMPORT AUDIT ===")
    for r in import_report:
        emit(r)

    if args.audit_imports_only:
        info_cnt = sum(1 for i in import_issues if i.severity == "INFO")
        if info_cnt:
            emit(f"\n--- Detailed Audit Notes ({info_cnt}) ---")
            for i in import_issues:
                if i.severity == "INFO":
                    loc = f"{i.file}:{i.line}" if i.line else i.file
                    emit(f"  [AUDIT] {loc} [{i.code}] {i.message}")
        return 0

    if not photo_root.exists():
        emit(f"FATAL: photo directory does not exist: {photo_root}", file=sys.stderr)
        return 2

    issues: list[Issue] = list(import_issues)
    by_rel, by_base = build_repo_index(root)

    photo_files = sorted(photo_root.rglob("*.txt"), key=lambda p: p.relative_to(root).as_posix())
    photo_set = set(photo_files)
    entry_files = [p for p in photo_files if p.relative_to(photo_root).parts[0] == "00_entry" or p == photo_root / "all.txt"]

    # 1. Basename uniqueness: hard-fail inside photo/, warn against external packs
    photo_basenames: dict[str, list[Path]] = defaultdict(list)
    for p in photo_files:
        if any(ord(ch) > 127 for ch in p.name):
            issues.append(Issue("ERROR", p.relative_to(root).as_posix(), None, "FILENAME_ASCII", "Non-ASCII filename"))
        photo_basenames[p.stem].append(p)

    for stem, plist in photo_basenames.items():
        if stem != "all" and "_in_" not in stem:
            issues.append(Issue("ERROR", plist[0].relative_to(root).as_posix(), None, "INDIA_NAMING", "India-pack basenames must contain the in_ segment"))
        if len(plist) > 1:
            joined = ", ".join(x.relative_to(root).as_posix() for x in plist)
            issues.append(Issue("ERROR", joined, None, "DUP_BASENAME_INTERNAL", f"Duplicate basename inside {args.photo_dir}/: {stem}.txt"))
        ext_hits = [x for x in by_base.get(stem, []) if x not in photo_set]
        if ext_hits and stem != "all":
            ext_joined = ", ".join(x.relative_to(root).as_posix() for x in ext_hits)
            issues.append(Issue("WARN", plist[0].relative_to(root).as_posix(), None, "DUP_BASENAME_EXTERNAL", f"Basename '{stem}.txt' also exists externally: {ext_joined}"))

    # 2. Parse all photo/ files + active external imports
    file_active_lines: dict[Path, list[str]] = {}
    graph: dict[Path, list[list[Path]]] = {}  # file -> list of tag-lists per active line
    referenced_files: set[Path] = set()
    stub_count = 0

    for p in list(photo_files) + sorted(active_imports):
        if not p.exists():
            continue
        rel_str = p.relative_to(root).as_posix()
        in_photo = p in photo_set
        rel_in_photo = p.relative_to(photo_root).as_posix() if in_photo else ""
        is_router = in_photo and (rel_in_photo.startswith("00_entry/") or rel_in_photo == "all.txt")
        is_scene = in_photo and p.name.startswith("ph_sc_")
        is_leaf = not is_router and not is_scene
        is_env = in_photo and p.name.endswith("_env.txt") and not is_scene and not is_router

        lines, directives, enc_issues = read_active_lines(p)
        issues.extend(enc_issues)
        for d_line, _ in directives:
            issues.append(Issue("ERROR", rel_str, d_line, "DIRECTIVE", "#@ lines are comments in this reader; remove directive"))

        file_active_lines[p] = [t for _, t in lines]
        line_refs: list[list[Path]] = []

        if not lines:
            if args.stage == "skeleton":
                stub_count += 1
            else:
                issues.append(Issue("ERROR", rel_str, None, "EMPTY_POOL", "Pool has 0 active lines"))
        elif is_leaf and in_photo and args.stage == "full":
            if len(lines) < 12:
                issues.append(Issue("WARN", rel_str, None, "POOL_SMALL", f"Leaf pool has only {len(lines)} lines (<12)"))
            elif len(lines) > 45:
                issues.append(Issue("WARN", rel_str, None, "POOL_LARGE", f"Leaf pool has {len(lines)} lines (>45)"))

        seen_lines: dict[str, int] = {}
        for lno, text in lines:
            if is_leaf:
                if text in seen_lines:
                    issues.append(Issue("WARN", rel_str, lno, "DUP_LINE", f"Exact duplicate of line {seen_lines[text]}"))
                else:
                    seen_lines[text] = lno

            if is_router:
                m = ROUTER_LINE_RE.match(text)
                if not m or "__" in m.group(1):
                    issues.append(Issue("ERROR", rel_str, lno, "ROUTER_SYNTAX", "Router line must contain exactly one __tag__ and no prose"))
                    continue

            if in_photo:
                issues.extend(check_line_lexical(rel_str, lno, text, is_leaf=is_leaf, is_env=is_env))
                if rel_in_photo.startswith("scenes/mono/") or rel_in_photo.startswith("shared/light/ph_sh_in_lgt_mono"):
                    for m in MONO_HUE_RE.finditer(text):
                        issues.append(Issue("ERROR", rel_str, lno, "MONO_HUE", f"Hue word in mono pool: '{m.group(0)}'"))
                if rel_in_photo.startswith("scenes/aerial/") or rel_in_photo == "shared/tech/ph_sh_in_tch_aerial.txt":
                    for m in AERIAL_BAD_RE.finditer(text):
                        issues.append(Issue("ERROR", rel_str, lno, "AERIAL_BAD_TECH", f"Forbidden aerial technique/format: '{m.group(0)}'"))
                if rel_in_photo == "scenes/arch/ph_loc_in_arc_modern_env.txt":
                    for m in ARCH_INTERIOR_RE.finditer(text):
                        issues.append(Issue("ERROR", rel_str, lno, "ARCH_INTERIOR", f"Modern-architecture env must stay exterior: '{m.group(0)}'"))

            if "_opt_underwater_macro" in text and "_cmp_env_mid" in text:
                issues.append(Issue("ERROR", rel_str, lno, "SCENE_SLOT_FIT", "Underwater macro optics require intimate composition, not env_mid"))
            if "_opt_astro_deep" in text and "_cmp_expansive" in text:
                issues.append(Issue("ERROR", rel_str, lno, "SCENE_SLOT_FIT", "Deep-sky optics conflict with expansive landscape composition"))

            tags = TAG_RE.findall(text)
            if len(tags) != len(set(tags)):
                issues.append(Issue("WARN", rel_str, lno, "REPEAT_TAG", "Same __tag__ appears more than once on one line (will resolve twice)"))

            resolved_on_line: list[Path] = []
            for raw_tag in tags:
                target = resolve_tag(raw_tag, by_rel, by_base)
                if target is None:
                    issues.append(Issue("ERROR", rel_str, lno, "UNRESOLVED_TAG", f"Unresolved tag: __{raw_tag}__"))
                    continue
                if target not in photo_set and target not in active_imports:
                    issues.append(
                        Issue(
                            "ERROR",
                            rel_str,
                            lno,
                            "UNLISTED_IMPORT",
                            f"External tag __{raw_tag}__ is not marked 'active' in photo_shared_imports.json",
                        )
                    )
                    continue
                referenced_files.add(target)
                resolved_on_line.append(target)
            line_refs.append(resolved_on_line)

        graph[p] = line_refs

    # 3. Orphan checks (hard-fail inside photo/ excl 00_entry; warn for unused active imports)
    for p in photo_files:
        if p in entry_files:
            continue
        if p not in referenced_files:
            issues.append(Issue("ERROR", p.relative_to(root).as_posix(), None, "ORPHAN_INTERNAL", "Unreferenced file inside photo/"))

    for ext_p in sorted(active_imports):
        if ext_p not in referenced_files:
            issues.append(Issue("WARN", ext_p.relative_to(root).as_posix(), None, "ORPHAN_IMPORT", "Active manifest import is not referenced by photo/"))

    # 4. Cycle detection, tree depth, and worst-case resolution pass count
    memo_passes: dict[Path, int] = {}
    memo_depth: dict[Path, int] = {}
    visiting: set[Path] = set()

    def analyze_node(node: Path) -> tuple[int, int]:
        if node in memo_passes:
            return memo_passes[node], memo_depth[node]
        if node in visiting:
            issues.append(Issue("ERROR", node.relative_to(root).as_posix(), None, "CYCLE", "Circular wildcard reference detected"))
            return 999, 999
        visiting.add(node)
        worst_p = 1
        worst_d = 0
        for line_targets in graph.get(node, []):
            if not line_targets:
                continue
            line_p = 1 + sum(analyze_node(ch)[0] for ch in line_targets)
            line_d = 1 + max(analyze_node(ch)[1] for ch in line_targets)
            worst_p = max(worst_p, line_p)
            worst_d = max(worst_d, line_d)
        visiting.remove(node)
        memo_passes[node] = worst_p
        memo_depth[node] = worst_d
        return worst_p, worst_d

    emit("\n=== ENTRY ROUTER PASS & DEPTH BUDGET ===")
    for ef in entry_files:
        passes, depth = analyze_node(ef)
        rel = ef.relative_to(root).as_posix()
        emit(f"  {rel:44s} | worst_passes={passes:2d}/50 | max_depth={depth}")
        if passes > 45:
            issues.append(Issue("ERROR", rel, None, "PASS_BUDGET", f"Worst-case passes ({passes}) exceeds safe ceiling (45 / 50 hard limit)"))
        elif passes > 20:
            issues.append(Issue("WARN", rel, None, "PASS_HIGH", f"Worst-case passes ({passes}) > 20"))

    # 5. Deterministic simulation in full stage
    if args.stage == "full":
        emit(f"\n=== DETERMINISTIC SIMULATION ({args.samples} samples/router, seed={args.seed}) ===")
        rng = random.Random(args.seed)  # noqa: S311
        for ef in entry_files:
            rel = ef.relative_to(root).as_posix()
            word_counts: list[int] = []
            for s_idx in range(args.samples):
                out, p_used, c_used, err = simulate_prompt(ef, root, by_rel, by_base, file_active_lines, rng)
                if err:
                    issues.append(Issue("ERROR", rel, None, "SIM_FAIL", f"Sample #{s_idx + 1}: {err}"))
                    continue
                if out is None:
                    issues.append(Issue("ERROR", rel, None, "SIM_FAIL", f"Sample #{s_idx + 1}: simulator returned no text"))
                    continue
                apertures = re.findall(r"\bf/\d+(?:\.\d+)?", out)
                if len(apertures) > 1:
                    issues.append(Issue("ERROR", rel, None, "DOUBLE_APERTURE", f"Sample #{s_idx + 1}: multiple aperture values: {', '.join(apertures)}"))
                wc = len(out.split())
                word_counts.append(wc)
                if wc < 55 or wc > 95:
                    issues.append(Issue("WARN", rel, None, "WORD_COUNT", f"Sample #{s_idx + 1}: {wc} words (target 55-95)"))
            if word_counts:
                emit(f"  {rel:44s} | words min={min(word_counts)} avg={sum(word_counts)//len(word_counts)} max={max(word_counts)}")

    # Summary
    errors = [i for i in issues if i.severity == "ERROR"]
    warns = [i for i in issues if i.severity == "WARN"]

    if errors:
        emit(f"\n=== ERRORS ({len(errors)}) ===")
        for i in errors:
            loc = f"{i.file}:{i.line}" if i.line else i.file
            emit(f"  [ERROR] {loc} [{i.code}] {i.message}")

    if warns:
        emit(f"\n=== WARNINGS ({len(warns)}) ===")
        for i in warns:
            loc = f"{i.file}:{i.line}" if i.line else i.file
            emit(f"  [WARN ] {loc} [{i.code}] {i.message}")

    emit(
        f"\nSUMMARY: stage={args.stage} | photo_files={len(photo_files)} | "
        f"routers={len(entry_files)} | stubs={stub_count} | "
        f"errors={len(errors)} | warnings={len(warns)}"
    )
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
