import argparse
import hashlib
import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

IGNORED_DIRS = {
    ".git",
    "node_modules",
    "dist",
    "build",
    "__pycache__",
    ".next",
    "vendor",
    ".venv",
    "venv",
    "coverage",
    ".cache",
    "out",
    "target",
    ".statelock",
}

DEFAULT_EXTENSIONS = {
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".mjs",
    ".cjs",
    ".py",
    ".php",
    ".java",
    ".go",
    ".rs",
}

GENERIC_SYMBOLS = {
    "main",
    "init",
    "default",
    "render",
    "setup",
    "index",
    "app",
    "get",
    "post",
    "put",
    "patch",
    "delete",
    "handler",
    "handle",
    "test",
    "run",
    "constructor",
    "tostring",
    "valueof",
    "update",
    "create",
    "load",
    "save",
    "start",
    "stop",
    "close",
    "open",
    "reset",
    "clear",
    "execute",
    "process",
    "build",
    "parse",
    "format",
    "validate",
    "fetch",
    "send",
    "config",
    "meta",
    "layout",
    "page",
    "loading",
    "error",
    "route",
    "middleware",
}

GENERIC_STEMS = {
    "index",
    "main",
    "app",
    "types",
    "utils",
    "helpers",
    "constants",
    "config",
    "routes",
    "schema",
    "models",
    "init",
    "__init__",
}

REQUIRED_STATE_SECTIONS = [
    "## 1. Non-Negotiable Invariants",
    "## 2. FROZEN Files & Contracts",
    "## 3. ACTIVE Scope",
    "## 4. Existing Symbol & Utility Registry",
    "## 5. Known Bugs & Root-Cause Log",
    "## 6. Dead Ends / Do Not Retry",
    "## 7. Next Single Action",
    "## 8. Unlock Audit Log",
]

MAX_TEXT_BYTES = 2 * 1024 * 1024

TWIN_SUFFIX_PATTERN = re.compile(
    r"(?:[-_.]?(?:v\d+|new|old|copy|final|temp|tmp|bak|backup|alt|draft|legacy|\d+))+$",
    re.IGNORECASE,
)

SYMBOL_PATTERNS = {
    ".js": [
        re.compile(r"^\s*export\s+(?:default\s+)?(?:async\s+)?function\s+([A-Za-z_$][A-Za-z0-9_$]{2,})", re.MULTILINE),
        re.compile(r"^\s*export\s+(?:default\s+)?class\s+([A-Za-z_$][A-Za-z0-9_$]{2,})", re.MULTILINE),
        re.compile(r"^\s*export\s+const\s+([A-Za-z_$][A-Za-z0-9_$]{2,})\s*=\s*(?:async\s*)?(?:\(|[A-Za-z_$][A-Za-z0-9_$]*\s*=>|function\b)", re.MULTILINE),
    ],
    ".py": [
        re.compile(r"^(?:async\s+)?def\s+([A-Za-z_][A-Za-z0-9_]{2,})\s*\(", re.MULTILINE),
        re.compile(r"^class\s+([A-Za-z_][A-Za-z0-9_]{2,})\s*[\(:]", re.MULTILINE),
    ],
    ".php": [
        re.compile(r"^\s*(?:public|protected|private)?\s*function\s+([A-Za-z_][A-Za-z0-9_]{2,})\s*\(", re.MULTILINE),
        re.compile(r"^\s*(?:final\s+|abstract\s+)?class\s+([A-Za-z_][A-Za-z0-9_]{2,})\b", re.MULTILINE),
    ],
    ".java": [
        re.compile(r"^\s*(?:public|protected|private)\s+(?:final\s+|abstract\s+)?(?:class|interface|enum|record)\s+([A-Za-z_][A-Za-z0-9_]{2,})\b", re.MULTILINE),
    ],
    ".go": [
        re.compile(r"^func\s+([A-Za-z_][A-Za-z0-9_]{2,})\s*\(", re.MULTILINE),
        re.compile(r"^type\s+([A-Za-z_][A-Za-z0-9_]{2,})\s+(?:struct|interface)\b", re.MULTILINE),
    ],
    ".rs": [
        re.compile(r"^\s*pub\s+(?:async\s+)?fn\s+([A-Za-z_][A-Za-z0-9_]{2,})\b", re.MULTILINE),
        re.compile(r"^\s*pub\s+(?:struct|enum|trait)\s+([A-Za-z_][A-Za-z0-9_]{2,})\b", re.MULTILINE),
    ],
}

for _ext in (".jsx", ".ts", ".tsx", ".mjs", ".cjs"):
    SYMBOL_PATTERNS[_ext] = SYMBOL_PATTERNS[".js"]


def _normalize_input_path(raw_path: str) -> str:
    return raw_path.strip().replace("\\", "/")


def _safe_resolve(root: Path, raw_path: str) -> Path:
    root_resolved = root.resolve()
    normalized = _normalize_input_path(raw_path)
    candidate = Path(normalized)
    if candidate.is_absolute():
        target = candidate.resolve()
    else:
        target = (root_resolved / candidate).resolve()
    try:
        target.relative_to(root_resolved)
    except ValueError as exc:
        raise ValueError(f"Path escapes project root: {raw_path}") from exc
    return target


def _rel_posix(root: Path, path: Path) -> str:
    return path.resolve().relative_to(root.resolve()).as_posix()


def _compute_file_info(path: Path, normalize_eol: bool = True) -> dict:
    raw = path.read_bytes()
    is_text = b"\x00" not in raw[:8192]
    data = raw
    line_count = 0
    if is_text:
        if normalize_eol:
            data = raw.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
        line_count = data.count(b"\n") + (1 if data and not data.endswith(b"\n") else 0)
    digest = hashlib.sha256(data).hexdigest()
    return {
        "sha256": digest,
        "bytes": len(data),
        "lines": line_count,
        "normalized_eol": bool(is_text and normalize_eol),
    }


def _parse_frozen_paths_from_state(state_path: Path) -> list:
    content = state_path.read_text(encoding="utf-8", errors="replace")
    lines = content.splitlines()
    in_section = False
    paths = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("## "):
            if stripped.startswith("## 2. FROZEN Files"):
                in_section = True
                continue
            if in_section:
                break
        if not in_section:
            continue
        if not stripped.startswith("|") or stripped.startswith("|---") or stripped.startswith("| ---"):
            continue
        cols = [c.strip() for c in stripped.strip("|").split("|")]
        if not cols:
            continue
        first = cols[0].strip("`").strip()
        if not first or first.lower() == "path":
            continue
        if "<" in first and ">" in first:
            continue
        paths.append(_normalize_input_path(first))
    return list(dict.fromkeys(paths))


def _walk_source_files(root: Path, extensions: set) -> list:
    results = []
    root_resolved = root.resolve()
    for dirpath, dirnames, filenames in os.walk(root_resolved):
        dirnames[:] = sorted(d for d in dirnames if d not in IGNORED_DIRS and not d.startswith("."))
        for fname in sorted(filenames):
            fpath = Path(dirpath) / fname
            if fpath.suffix.lower() not in extensions:
                continue
            if not fpath.is_file():
                continue
            try:
                if fpath.stat().st_size > MAX_TEXT_BYTES:
                    continue
            except OSError:
                continue
            results.append(fpath)
    return results


def _parse_extensions(ext_arg: str) -> set:
    if not ext_arg:
        return set(DEFAULT_EXTENSIONS)
    parsed = set()
    for item in ext_arg.split(","):
        cleaned = item.strip().lower()
        if not cleaned:
            continue
        if not cleaned.startswith("."):
            cleaned = "." + cleaned
        parsed.add(cleaned)
    return parsed or set(DEFAULT_EXTENSIONS)


def _emit(payload: dict, as_json: bool, lines: list) -> None:
    if as_json:
        print(json.dumps(payload, indent=2, sort_keys=False))
    else:
        for line in lines:
            print(line)


def cmd_snapshot(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"Error: root directory not found: {root}", file=sys.stderr)
        return 2

    raw_paths = []
    if args.state:
        state_path = _safe_resolve(root, args.state)
        if not state_path.is_file():
            print(f"Error: STATE file not found: {state_path}", file=sys.stderr)
            return 2
        raw_paths.extend(_parse_frozen_paths_from_state(state_path))
    if args.files:
        raw_paths.extend(_normalize_input_path(p) for p in args.files)

    unique_paths = list(dict.fromkeys(raw_paths))
    locked = {}
    missing = []
    for rp in unique_paths:
        target = _safe_resolve(root, rp)
        rel = _rel_posix(root, target)
        if not target.is_file():
            missing.append(rel)
            continue
        locked[rel] = _compute_file_info(target, normalize_eol=not args.raw_bytes)

    manifest = {
        "protocol": "statelock-protocol",
        "version": "1.0",
        "normalize_eol": not args.raw_bytes,
        "locked_count": len(locked),
        "missing_at_snapshot": sorted(missing),
        "files": dict(sorted(locked.items())),
    }

    if args.out:
        out_path = _safe_resolve(root, args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    text_lines = [f"SNAPSHOT: locked={len(locked)} missing={len(missing)}"]
    for rel, meta in manifest["files"].items():
        text_lines.append(f"  LOCKED  {meta['sha256'][:12]}  ({meta['lines']} lines)  {rel}")
    for rel in manifest["missing_at_snapshot"]:
        text_lines.append(f"  MISSING {rel}")
    if args.out:
        text_lines.append(f"Wrote manifest: {args.out}")

    _emit(manifest, args.json, text_lines)
    return 1 if missing else 0


def cmd_verify(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    manifest_path = _safe_resolve(root, args.manifest)
    if not manifest_path.is_file():
        print(f"Error: manifest not found: {manifest_path}", file=sys.stderr)
        return 2

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    normalize_eol = bool(manifest.get("normalize_eol", True))
    allowed = set()
    for item in args.allow_files or []:
        allowed.add(_rel_posix(root, _safe_resolve(root, item)))

    results = {
        "intact": [],
        "allowed_modified": [],
        "drifted": [],
        "missing": [],
    }

    for rel, expected in sorted(manifest.get("files", {}).items()):
        target = _safe_resolve(root, rel)
        if not target.is_file():
            results["missing"].append({"path": rel, "expected_sha256": expected.get("sha256", "")})
            continue
        actual = _compute_file_info(target, normalize_eol=normalize_eol)
        if actual["sha256"] == expected.get("sha256"):
            results["intact"].append({"path": rel, "sha256": actual["sha256"]})
        elif rel in allowed:
            results["allowed_modified"].append({
                "path": rel,
                "expected_sha256": expected.get("sha256", ""),
                "actual_sha256": actual["sha256"],
                "line_delta": actual["lines"] - expected.get("lines", 0),
            })
        else:
            results["drifted"].append({
                "path": rel,
                "expected_sha256": expected.get("sha256", ""),
                "actual_sha256": actual["sha256"],
                "line_delta": actual["lines"] - expected.get("lines", 0),
            })

    ok = not results["drifted"] and not results["missing"]
    payload = {
        "status": "PASS" if ok else "FAIL",
        "counts": {k: len(v) for k, v in results.items()},
        "results": results,
    }

    text_lines = [
        f"VERIFY: {payload['status']} | intact={len(results['intact'])} allowed={len(results['allowed_modified'])} drifted={len(results['drifted'])} missing={len(results['missing'])}"
    ]
    for item in results["drifted"]:
        delta = f"{item['line_delta']:+d}"
        text_lines.append(
            f"  DRIFTED {item['path']}  ({item['expected_sha256'][:12]} -> {item['actual_sha256'][:12]}, lines {delta})"
        )
    for item in results["missing"]:
        text_lines.append(f"  MISSING {item['path']}")
    for item in results["allowed_modified"]:
        text_lines.append(f"  ALLOWED {item['path']}  (explicitly unlocked)")

    _emit(payload, args.json, text_lines)
    return 0 if ok else 1


def _canonical_stem(stem: str) -> str:
    lowered = stem.lower()
    cleaned = TWIN_SUFFIX_PATTERN.sub("", lowered)
    return re.sub(r"[-_.]+", "", cleaned)


def cmd_scan_dupes(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"Error: root directory not found: {root}", file=sys.stderr)
        return 2

    extensions = _parse_extensions(args.ext)
    files = _walk_source_files(root, extensions)

    hash_groups = defaultdict(list)
    stem_groups = defaultdict(list)
    symbol_groups = defaultdict(list)

    for fpath in files:
        rel = _rel_posix(root, fpath)
        info = _compute_file_info(fpath, normalize_eol=True)
        if info["bytes"] >= 64:
            hash_groups[info["sha256"]].append(rel)

        base_stem = _canonical_stem(fpath.stem)
        parent_key = _rel_posix(root, fpath.parent)
        if len(base_stem) >= 3:
            stem_groups[(parent_key, fpath.suffix.lower(), base_stem)].append(rel)

        patterns = SYMBOL_PATTERNS.get(fpath.suffix.lower(), [])
        if patterns:
            text = fpath.read_text(encoding="utf-8", errors="replace")
            seen_in_file = set()
            for pat in patterns:
                for match in pat.finditer(text):
                    sym = match.group(1)
                    if sym.lower() in GENERIC_SYMBOLS or sym.startswith("_"):
                        continue
                    if sym in seen_in_file:
                        continue
                    seen_in_file.add(sym)
                    symbol_groups[sym].append(rel)

    exact_dupes = [sorted(paths) for paths in hash_groups.values() if len(paths) > 1]
    twin_files = [
        {"canonical": base, "folder": folder, "files": sorted(paths)}
        for (folder, _ext, base), paths in sorted(stem_groups.items())
        if len(paths) > 1
    ]
    duplicate_symbols = [
        {"symbol": sym, "files": sorted(paths)}
        for sym, paths in sorted(symbol_groups.items())
        if len(paths) > 1
    ]

    total_findings = len(exact_dupes) + len(twin_files) + len(duplicate_symbols)
    payload = {
        "scanned_files": len(files),
        "total_findings": total_findings,
        "exact_duplicate_files": exact_dupes,
        "twin_filenames": twin_files,
        "duplicate_symbols": duplicate_symbols,
    }

    text_lines = [
        f"SCAN-DUPES: scanned={len(files)} exact_dupes={len(exact_dupes)} twin_files={len(twin_files)} dup_symbols={len(duplicate_symbols)}"
    ]
    for grp in exact_dupes:
        text_lines.append(f"  EXACT-DUPE  {' == '.join(grp)}")
    for grp in twin_files:
        text_lines.append(f"  TWIN-FILES  [{grp['canonical']}] {', '.join(grp['files'])}")
    for grp in duplicate_symbols:
        text_lines.append(f"  DUP-SYMBOL  {grp['symbol']} -> {', '.join(grp['files'])}")

    _emit(payload, args.json, text_lines)
    if args.strict and total_findings > 0:
        return 1
    return 0


def cmd_check_state(args: argparse.Namespace) -> int:
    state_path = Path(args.state).resolve()
    if not state_path.is_file():
        print(f"Error: STATE file not found: {state_path}", file=sys.stderr)
        return 2

    content = state_path.read_text(encoding="utf-8", errors="replace")
    lines = content.splitlines()
    line_count = len(lines)

    missing_sections = [s for s in REQUIRED_STATE_SECTIONS if s not in content]
    warnings = []
    errors = []

    if missing_sections:
        for sec in missing_sections:
            errors.append(f"Missing required section: {sec}")

    if line_count > 220:
        errors.append(f"Line count {line_count} exceeds hard ceiling 220; compact STATE.md in SNAPSHOT mode")
    elif line_count > 120:
        warnings.append(f"Line count {line_count} exceeds target budget 120; consider pruning resolved notes")

    frozen_paths = _parse_frozen_paths_from_state(state_path)
    missing_frozen = []
    if args.root:
        root = Path(args.root).resolve()
        for fp in frozen_paths:
            try:
                target = _safe_resolve(root, fp)
                if not target.is_file():
                    missing_frozen.append(fp)
            except ValueError:
                errors.append(f"Invalid FROZEN path escaping root: {fp}")
        for mp in missing_frozen:
            warnings.append(f"FROZEN path not found on disk: {mp}")

    ok = len(errors) == 0 and (not args.strict or len(warnings) == 0)
    payload = {
        "status": "PASS" if ok else "FAIL",
        "lines": line_count,
        "frozen_entries": len(frozen_paths),
        "missing_frozen": missing_frozen,
        "errors": errors,
        "warnings": warnings,
    }

    text_lines = [
        f"CHECK-STATE: {payload['status']} | lines={line_count} frozen={len(frozen_paths)} errors={len(errors)} warnings={len(warnings)}"
    ]
    for err in errors:
        text_lines.append(f"  ERROR   {err}")
    for warn in warnings:
        text_lines.append(f"  WARNING {warn}")

    _emit(payload, args.json, text_lines)
    return 0 if ok else 1


def cmd_blast_radius(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"Error: root directory not found: {root}", file=sys.stderr)
        return 2

    target_raw = _normalize_input_path(args.target)
    extensions = _parse_extensions(args.ext)
    files = _walk_source_files(root, extensions)

    frozen_set = set()
    if args.state:
        state_path = _safe_resolve(root, args.state)
        if state_path.is_file():
            for fp in _parse_frozen_paths_from_state(state_path):
                try:
                    frozen_set.add(_rel_posix(root, _safe_resolve(root, fp)))
                except ValueError:
                    continue

    terms = {target_raw}
    target_rel = None
    try:
        candidate = _safe_resolve(root, target_raw)
    except ValueError:
        candidate = None
    if candidate and candidate.is_file():
        target_rel = _rel_posix(root, candidate)
        terms.add(candidate.name)
        rel_no_ext = target_rel.rsplit(".", 1)[0]
        if "/" in rel_no_ext:
            terms.add(rel_no_ext)
            tail_two = "/".join(rel_no_ext.split("/")[-2:])
            terms.add(tail_two)
        if candidate.stem.lower() not in GENERIC_STEMS:
            terms.add(candidate.stem)

    term_patterns = [re.compile(r"\b" + re.escape(t) + r"\b") for t in sorted(terms) if len(t) >= 2]
    dependents = []

    for fpath in files:
        rel = _rel_posix(root, fpath)
        if target_rel and rel == target_rel:
            continue
        text = fpath.read_text(encoding="utf-8", errors="replace")
        matched_lines = []
        for idx, line in enumerate(text.splitlines(), start=1):
            if any(pat.search(line) for pat in term_patterns):
                matched_lines.append(idx)
                if len(matched_lines) >= 8:
                    break
        if matched_lines:
            dependents.append({
                "path": rel,
                "frozen": rel in frozen_set,
                "lines": matched_lines,
            })

    frozen_hits = [d for d in dependents if d["frozen"]]
    payload = {
        "target": target_raw,
        "dependent_count": len(dependents),
        "frozen_dependent_count": len(frozen_hits),
        "dependents": dependents,
    }

    text_lines = [
        f"BLAST-RADIUS: target={target_raw} dependents={len(dependents)} frozen_dependents={len(frozen_hits)}"
    ]
    for dep in dependents:
        flag = "[FROZEN DEPENDENT]" if dep["frozen"] else "[EDITABLE]"
        line_str = ",".join(str(n) for n in dep["lines"])
        text_lines.append(f"  {flag:18s} {dep['path']}  (lines: {line_str})")

    _emit(payload, args.json, text_lines)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="statelock_guard",
        description="Read-only state lock, drift, duplicate, and blast-radius verifier for StateLock Protocol.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_snap = sub.add_parser("snapshot", help="Compute SHA-256 baseline hashes for FROZEN files.")
    p_snap.add_argument("--root", default=".", help="Project root directory.")
    p_snap.add_argument("--state", help="Path to STATE.md to read FROZEN file paths.")
    p_snap.add_argument("--files", nargs="*", help="Additional file paths to lock.")
    p_snap.add_argument("--out", help="Output JSON manifest path inside root.")
    p_snap.add_argument("--raw-bytes", action="store_true", help="Hash raw bytes without EOL normalization.")
    p_snap.add_argument("--json", action="store_true", help="Emit structured JSON output.")
    p_snap.set_defaults(func=cmd_snapshot)

    p_ver = sub.add_parser("verify", help="Check locked files for unauthorized drift or deletion.")
    p_ver.add_argument("--root", default=".", help="Project root directory.")
    p_ver.add_argument("--manifest", required=True, help="Path to JSON manifest inside root.")
    p_ver.add_argument("--allow-files", nargs="*", help="Explicitly unlocked files permitted to differ.")
    p_ver.add_argument("--json", action="store_true", help="Emit structured JSON output.")
    p_ver.set_defaults(func=cmd_verify)

    p_dup = sub.add_parser("scan-dupes", help="Detect exact duplicate files, twin filenames, and duplicate symbols.")
    p_dup.add_argument("--root", default=".", help="Project root directory.")
    p_dup.add_argument("--ext", default="", help="Comma-separated extensions to scan.")
    p_dup.add_argument("--strict", action="store_true", help="Return exit code 1 if any finding is detected.")
    p_dup.add_argument("--json", action="store_true", help="Emit structured JSON output.")
    p_dup.set_defaults(func=cmd_scan_dupes)

    p_chk = sub.add_parser("check-state", help="Validate STATE.md schema, line budget, and FROZEN paths.")
    p_chk.add_argument("--state", required=True, help="Path to STATE.md.")
    p_chk.add_argument("--root", help="Optional project root to verify FROZEN file existence.")
    p_chk.add_argument("--strict", action="store_true", help="Treat warnings as failures.")
    p_chk.add_argument("--json", action="store_true", help="Emit structured JSON output.")
    p_chk.set_defaults(func=cmd_check_state)

    p_br = sub.add_parser("blast-radius", help="Find files referencing a target file or symbol before editing.")
    p_br.add_argument("--root", default=".", help="Project root directory.")
    p_br.add_argument("--target", required=True, help="Relative file path or symbol name.")
    p_br.add_argument("--state", help="Optional STATE.md to flag FROZEN dependents.")
    p_br.add_argument("--ext", default="", help="Comma-separated extensions to scan.")
    p_br.add_argument("--json", action="store_true", help="Emit structured JSON output.")
    p_br.set_defaults(func=cmd_blast_radius)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    try:
        return args.func(args)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
