---
name: statelock-protocol
description: Lock project state, prevent duplicate files or helper functions, enforce minimal blast radius during debugging and refactors, detect unauthorized drift in finalized modules, and generate compact STATE.md handoff snapshots for AI coding agents across long or multi-session development workflows.
---

# StateLock Protocol

Keep long coding sessions and multi-session AI agent workflows deterministic, drift-free, and free of duplicate code. Every edit is bounded, every finalized contract stays locked, and every handoff preserves exact engineering state inside a lean `STATE.md`.

## Core Invariants

1. **Zero Silent Drift:** Files and public contracts marked `FROZEN` in `STATE.md` are read-only until explicitly unlocked by the user.
2. **Zero Parallel Reinvention:** Never create a new file, component, hook, utility, or service before auditing existing symbols and confirming reuse or extension cannot solve the task.
3. **Minimal Blast Radius:** A bug fix or feature touches only the smallest set of layers required by the confirmed root cause—never adjacent working modules.
4. **Evidence Over Claims:** Report completion only after checking diff scope, caller integrity, and actual verification output (or `scripts/statelock_guard.py` when Python 3 is available).

## What This Skill Does

1. Initializes and maintains a compact `STATE.md` state-lock ledger tracking `FROZEN` files with SHA-256 lock hashes, `ACTIVE` editable scope, an existing symbol registry, open root-cause logs, dead ends, and the single next action.
2. Enforces a mandatory Pre-Edit Gate before any file creation or edit, requiring an existing-code reuse audit, explicit `IN SCOPE` vs `FROZEN` blast-radius boundaries, and caller impact checks.
3. Prevents duplicate files and parallel helper cloning through a strict 5-step Reuse-First decision ladder and an automated duplicate/twin-filename scanner (`scripts/statelock_guard.py scan-dupes`).
4. Protects working code against regression by mapping dependents before editing (`blast-radius`), verifying SHA-256 drift against locked baselines (`verify`), and enforcing root-cause debugging instead of symptom patching.
5. Compacts context across long chats or new sessions via `SNAPSHOT` mode, pruning stale narration while retaining locked contracts, helper indexes, and failed approaches so agents do not repeat dead ends.

## Mode Router

Select the single mode matching the current request. Do not run full initialization when only performing a targeted edit.

| Mode | When to Use | Required Outputs |
| --- | --- | --- |
| `INIT` | Adopting StateLock on a repo or locking a newly working baseline | Populated `STATE.md` using `templates/STATE.md` + baseline hash snapshot |
| `PRE-EDIT` | Before creating a file, adding a helper, refactoring, or fixing a bug | Completed `templates/pre-edit-gate.md` + reuse verdict + blast-radius lock |
| `VERIFY` | Immediately after making edits or claiming a bug is fixed | Drift check (`INTACT`/`DRIFTED`/`MISSING`), duplicate check, caller check, test result |
| `SNAPSHOT` | Milestone finished, chat growing long, or preparing to switch sessions | Updated compact `STATE.md` (target <= 120 lines) + single next executable action |

## Execution Protocol

Consult `references/protocol-rules.md` for full contract, state-machine, and conflict-resolution rules. Consult `references/failure-modes.md` when diagnosing recurring AI regressions.

### 1. `INIT` Mode
1. Read the project directory structure and key entry files without modifying source code.
2. Identify already-working, verified modules that should be `FROZEN`, and list current work under `ACTIVE`.
3. Index reusable utilities, hooks, services, and components in Section 4 (`Existing Symbol & Utility Registry`).
4. Copy `templates/STATE.md` to `STATE.md` at the project root and populate all 8 sections concretely.
5. If Python 3 is available, generate baseline lock hashes:
   ```text
   python3 scripts/statelock_guard.py snapshot --root . --state STATE.md --out .statelock/manifest.json
   ```
   Store the returned 12-char hash prefixes (or full hashes) in the `Lock SHA-256` column of `STATE.md`, then validate schema compliance with `check-state`.

### 2. `PRE-EDIT` Mode (Mandatory Before Every Edit or New File)
1. Read `STATE.md` first (if present). Verify every target file is **not** in `FROZEN`.
   - If a required file **is** `FROZEN`, **stop immediately** before editing. Report the exact contract conflict and ask for explicit user unlock approval.
2. Search the repository and `STATE.md` Section 4 for existing functions, classes, components, hooks, styles, or helpers covering the same responsibility.
3. Apply the Reuse-First ladder from `references/protocol-rules.md`:
   - Reuse as-is -> Parameterize -> Extend existing file -> Extract shared unit and update callers -> Create new file (only as a last resort with explicit justification).
4. Check dependents before editing any exported symbol, prop, route, type, or schema. With Python 3:
   ```text
   python3 scripts/statelock_guard.py blast-radius --root . --target <file_or_symbol> --state STATE.md
   ```
5. For bug fixes, confirm the root cause and separate it from symptom callers before planning any edit. Never patch a downstream symptom or add silent catch-all fallbacks to hide an upstream error.
6. Emit a concise Pre-Edit Gate following `templates/pre-edit-gate.md`, explicitly listing `IN SCOPE` and `OUT OF SCOPE / FROZEN` files.

### 3. `VERIFY` Mode (Mandatory Before Reporting Done)
1. Confirm every edited or newly created file appears inside the Pre-Edit Gate `IN SCOPE` list. Revert or disclose any unintended touch immediately.
2. Confirm no `FROZEN` file changed, no dead-code twin file (`*V2`, `*New`, `*Copy`, `*Backup`) was introduced, and no duplicate helper was cloned.
3. With Python 3, run:
   ```text
   python3 scripts/statelock_guard.py verify --root . --manifest .statelock/manifest.json
   python3 scripts/statelock_guard.py scan-dupes --root .
   ```
4. Execute the project's actual lint, typecheck, build, or targeted test command from `STATE.md`. Report only verified output—never assume or fabricate passing checks.
5. For bug fixes, confirm the exact failing scenario is fixed at its origin and adjacent flows remain untouched.

### 4. `SNAPSHOT` Mode (Context-Decay Prevention & Session Handoff)
1. Update `STATE.md` strictly using `templates/STATE.md`.
2. Promote newly verified stable files from `ACTIVE` to `FROZEN` and refresh `.statelock/manifest.json` only after `VERIFY` passes.
3. Add newly built reusable helpers to Section 4 so the next session finds and reuses them.
4. Prune resolved bug entries and verbose narrative so `STATE.md` stays concise (target <= 120 lines; hard ceiling 220 lines).
5. Preserve Section 6 (`Dead Ends / Do Not Retry`) with concrete reasons for every failed approach.
6. Set Section 7 (`Next Single Action`) to exactly **one** unambiguous step plus its verification check.
7. Validate with:
   ```text
   python3 scripts/statelock_guard.py check-state --state STATE.md --root .
   ```

## Unlock Protocol (Modifying a `FROZEN` File)

A `FROZEN` file may be edited **only** when the user explicitly names that file or contract and requests changing it. When unlocked:
1. Move the file entry from Section 2 (`FROZEN`) to Section 3 (`ACTIVE`) in `STATE.md`.
2. Append a dated entry to Section 8 (`Unlock Audit Log`) noting file path, reason, and expected contract impact.
3. Check all dependents via `blast-radius` before editing.
4. Once `VERIFY` passes, move the file back to `FROZEN` and regenerate `.statelock/manifest.json` (or pass `--allow-files` during transitional verification).

## Hard Boundaries

- Never modify, reformat, rename, or reorganize a `FROZEN` file during unrelated work.
- Never create parallel twin files (`helper2`, `ComponentV2`, `utils_new`, `service_copy`) instead of updating or consolidating the canonical module.
- Never remove, rename, or alter public props, API payloads, routes, or database columns without listing every caller first.
- Never swallow errors with empty catches, mock fallbacks, or weakened validation to make a bug appear resolved.
- Never leave half-migrated old and new implementations wired side by side without an explicit migration step logged in `STATE.md`.
- Never read, print, hardcode, or log secret credentials or `.env` values into `STATE.md` or snapshots.

## Optional Automated Guard Script

`scripts/statelock_guard.py` requires only Python 3 standard library modules—zero external installs, zero network access, zero shell execution, and zero environment harvesting. Available subcommands:

- `snapshot --root . --state STATE.md --out .statelock/manifest.json` — hash all `FROZEN` files (EOL-normalized SHA-256).
- `verify --root . --manifest .statelock/manifest.json [--allow-files path ...]` — detect `DRIFTED` or `MISSING` locked files (exit code `1` on violation).
- `scan-dupes --root . [--ext .js,.ts,.py] [--strict]` — flag twin/versioned filenames, duplicate top-level exports/functions/classes across files, and identical duplicate files.
- `blast-radius --root . --target <file_or_symbol> [--state STATE.md]` — list every file and line referencing the target and mark `[FROZEN DEPENDENT]` callers.
- `check-state --state STATE.md [--root .] [--strict]` — validate required sections, line budget, template placeholders, and lock path existence.

All subcommands accept `--json` for structured output. If Python 3 is unavailable in the runtime environment, execute the exact same checks manually using repository search and file-reading tools.
