<p align="center">
  <img src="./assets/banner.jpeg" alt="StateLOCK Protocol Banner" width="100%" />
</p>

<h1 align="center">StateLOCK Protocol</h1>

<p align="center">
  <strong>AI Coding Agent Context &amp; State-Locking Guard</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.8%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.8+" />
  <img src="https://img.shields.io/badge/Dependencies-Zero-00C853?style=flat-square" alt="Zero Dependencies" />
  <img src="https://img.shields.io/badge/Modes-4-0EA5E9?style=flat-square" alt="4 Modes" />
</p>

A state-lock protocol and zero-dependency Python 3 verifier that keeps AI coding agents predictable, drift-free, and free of duplicate code across long or multi-session development workflows.

## Why StateLOCK?

Long AI coding sessions suffer from **context rot**: agents forget finalized decisions, create duplicate helper files (`*V2`, `*New`, `*Copy`), silently break working modules during unrelated bug fixes, and repeat failed approaches after switching chats.

**StateLOCK Protocol** solves this by locking verified files in a compact `STATE.md` ledger, enforcing a mandatory Pre-Edit Gate before any code change, and verifying file integrity with SHA-256 hashes.

## What's Inside

```text
StateLOCK-protocol/
├── assets/
│   └── banner.jpeg              # Repository banner image
├── references/
│   ├── failure-modes.md         # 10 recurring AI regression patterns & fixes
│   └── protocol-rules.md        # Reuse-first ladder, conflict rules, state machine
├── scripts/
│   └── statelock_guard.py       # Zero-dependency Python 3 CLI verifier
├── templates/
│   ├── pre-edit-gate.md         # Pre-edit audit & blast-radius checklist
│   └── STATE.md                 # Compact 8-section project state ledger
├── .gitignore                   # Ignores __pycache__/ and .statelock/
├── README.md                    # Documentation & CLI reference
└── SKILL.md                     # 4-mode agent protocol & hard boundaries
```

## The 4 Modes

| Mode | When to Use | What It Does |
| --- | --- | --- |
| `INIT` | Project has no `STATE.md` yet | Scans structure, locks stable files as `FROZEN`, indexes reusable symbols, and creates baseline SHA-256 hashes |
| `PRE-EDIT` | Before creating a file, helper, or fixing a bug | Enforces Reuse-First audit, checks dependents, and locks `IN SCOPE` vs `FROZEN` boundaries |
| `VERIFY` | Right after editing or fixing a bug | Checks SHA-256 drift, scans for duplicate files/symbols, and confirms project checks pass |
| `SNAPSHOT` | Milestone done or chat getting long | Updates `STATE.md` (target <= 120 lines), records dead ends, and sets 1 next action |

## How to `INIT` (If Your Project Doesn't Have `STATE.md` Yet)

1. Open your target project in VS Code (keep `StateLOCK-protocol` in one central folder, e.g. `C:\AllCode\statelock-protocol`).
2. Add `.statelock/` to your project's `.gitignore` so local hash manifests are not committed.
3. Give your AI coding agent this prompt:
   > Read `C:\AllCode\statelock-protocol\SKILL.md`. This project does not have a `STATE.md` yet. Run `INIT` mode: inspect the repository structure without modifying source code, copy `C:\AllCode\statelock-protocol\templates\STATE.md` to `STATE.md` at the project root, populate all 8 sections concretely (`FROZEN` files, `ACTIVE` scope, existing reusable symbols), and verify with `statelock_guard.py`.
4. Run the baseline check and lock snapshot in PowerShell from your project root:
   ```powershell
   python C:\AllCode\statelock-protocol\scripts\statelock_guard.py check-state --state STATE.md --root .
   python C:\AllCode\statelock-protocol\scripts\statelock_guard.py snapshot --root . --state STATE.md --out .statelock/manifest.json
   python C:\AllCode\statelock-protocol\scripts\statelock_guard.py scan-dupes --root .
   ```

## Daily Usage (After `INIT`)

Start any new coding session or bug-fix request with:
> Read `STATE.md` and `C:\AllCode\statelock-protocol\SKILL.md` first. Run `PRE-EDIT` before editing or creating files, do not touch `FROZEN` files without explicit unlock approval, and finish with `VERIFY` using `python C:\AllCode\statelock-protocol\scripts\statelock_guard.py`.

## PowerShell CLI Reference

Requires **Python 3** (standard library only, no `pip install`). All commands support `--json`.

```powershell
# 1. Create or refresh baseline SHA-256 hashes for FROZEN files
python C:\AllCode\statelock-protocol\scripts\statelock_guard.py snapshot --root . --state STATE.md --out .statelock/manifest.json

# 2. Verify locked files for unauthorized drift or deletion
python C:\AllCode\statelock-protocol\scripts\statelock_guard.py verify --root . --manifest .statelock/manifest.json

# 3. Verify while explicitly allowing an unlocked file
python C:\AllCode\statelock-protocol\scripts\statelock_guard.py verify --root . --manifest .statelock/manifest.json --allow-files src/path/to/file.js

# 4. Scan for exact duplicate files, twin filenames (*V2, *New, *Copy), and duplicate exported symbols
python C:\AllCode\statelock-protocol\scripts\statelock_guard.py scan-dupes --root .

# 5. Map files and FROZEN dependents referencing a file or symbol before editing
python C:\AllCode\statelock-protocol\scripts\statelock_guard.py blast-radius --root . --target src/utils/date.js --state STATE.md

# 6. Validate STATE.md schema, line budget, and FROZEN paths
python C:\AllCode\statelock-protocol\scripts\statelock_guard.py check-state --state STATE.md --root .
```

> **Note:** On Windows PowerShell, use `python` (or `py -3`) if `python3` is not mapped. Pass `--ext .js,.jsx,.css,.html,.sql` to `scan-dupes` or `blast-radius` when scanning additional file types.

## Key Invariants

- **Zero Silent Drift:** `FROZEN` files are read-only until explicitly unlocked and logged in `STATE.md` Section 8.
- **Reuse First:** Never create a new file or helper before checking `STATE.md` Section 4 and existing modules.
- **EOL-Safe Hashing:** `snapshot` and `verify` normalize CRLF/LF by default so Windows/Linux line endings do not trigger false drift alerts.
