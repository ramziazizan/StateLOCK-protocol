# Pre-Edit Gate

Emit and verify this gate BEFORE creating a new file or modifying existing source code.

## 1. Objective (1 Sentence)
- <Exact goal of this edit or bug fix>

## 2. Existing Code & Anti-Duplication Audit
- **Files / Symbols Searched:** `<keywords, paths, STATE.md Section 4 entries checked>`
- **Closest Existing Matches:** `<file:symbol or "None found">`
- **Reuse-First Verdict:** `REUSE` | `PARAMETERIZE` | `EXTEND` | `EXTRACT` | `CREATE_NEW`
- **Justification (required if `CREATE_NEW`):** `<why Reuse/Parameterize/Extend/Extract cannot cover this>`

## 3. Blast Radius Lock
- **IN SCOPE (may edit/create):**
  - `<exact/file/path>`
- **OUT OF SCOPE / FROZEN (verified untouched):**
  - `<adjacent/working/or/frozen/path>`

## 4. Contract & Caller Impact
- **Public Contract Changed?** `NO` | `YES` (exports, props, types, routes, schema, CSS tokens)
- **Dependents Checked (`blast-radius`):** `<count and file list, or "N/A - private internal">`
- **Root Cause vs Symptom (for bug fixes):**
  - Root Cause Origin: `<file:line or behavior>`
  - Symptom Caller (do not band-aid): `<file:line or "None">`

## 5. Verification Plan
- **Lock Check:** `python3 scripts/statelock_guard.py verify --root . --manifest .statelock/manifest.json`
- **Duplicate Check:** `python3 scripts/statelock_guard.py scan-dupes --root .`
- **Project Check:** `<exact lint/typecheck/build/test command>`
