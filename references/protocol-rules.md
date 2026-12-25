# StateLock Protocol Rules

Detailed engineering invariants backing `SKILL.md`. Follow these rules whenever executing `INIT`, `PRE-EDIT`, `VERIFY`, or `SNAPSHOT`.

## 1. Conflict Resolution Hierarchy

When instructions or context conflict, resolve strictly in this order (highest wins):

1. Explicit instruction from the user in the **current turn** (including an explicit unlock of a `FROZEN` file).
2. Locked contracts and `FROZEN` boundaries recorded in `STATE.md`.
3. Existing repository conventions (naming, directory layout, module boundaries, design tokens).
4. General engineering defaults.

Never let an older habit or generic pattern override levels 1–3.

## 2. File Status State Machine

Every tracked file in the active codebase sits in one of four explicit states:

| State | Meaning | Allowed Changes | Transition Rule |
| --- | --- | --- | --- |
| `FROZEN` | Verified, working contract relied on by other modules or finalized by user | None (read-only) | Moves to `ACTIVE` only after explicit user unlock + audit log entry |
| `ACTIVE` | Currently being created, modified, or debugged for the active milestone | Scoped edits listed in Pre-Edit Gate | Moves to `FROZEN` only after `VERIFY` passes |
| `DEPRECATED` | Scheduled for removal after callers migrate | Removal of callers only; no new usages allowed | Moves to `REMOVED` once `blast-radius` shows zero callers |
| `REMOVED` | Deleted cleanly with zero remaining references | None | Prune from `STATE.md` at next `SNAPSHOT` |

### What Belongs in `FROZEN`
- Entry points, routers, and layout shells whose contracts are settled.
- Shared UI primitives, design tokens, and typography/spacing scales already approved.
- Database schemas, migrations already applied, and public API request/response contracts.
- Pure utilities, formatters, and validation modules passing tests.
- Any file the user states is "fixed", "done", "don't touch", or "final".

### What Should Stay Out of `FROZEN`
- Ephemeral scratch files, generated build folders, lockfiles managed by package managers, and actively evolving feature files still in draft.

## 3. Anti-Duplication Decision Ladder (Reuse-First)

Before creating **any** new file, component, hook, helper, middleware, or service, step through levels 1 to 5 in order and stop at the first level that fits:

1. **Reuse as-is:** An existing symbol already performs the needed behavior. Import and call it directly.
2. **Parameterize:** An existing symbol covers 80%+ of the behavior. Add an optional parameter with a backward-compatible default (only if the file is `ACTIVE` or explicitly unlocked).
3. **Extend the canonical module:** Add the closely related function into the existing module that owns that domain (e.g., add a date parser into the existing date helper file rather than creating `dateUtils2`).
4. **Extract and consolidate:** Two `ACTIVE` files share near-identical logic. Extract one shared helper into the canonical utilities folder and update **both** callers in the same edit pass.
5. **Create a new file (last resort):** Permitted **only** when the responsibility is genuinely distinct from every existing registry entry, no canonical file owns that domain, and the Pre-Edit Gate states in one sentence why levels 1–4 do not fit.

### Forbidden Parallel Patterns
- Suffix cloning: `*V2`, `*New`, `*Old`, `*Copy`, `*Final`, `*Temp`, `*Backup`, `*Alt`, `*2`.
- Dual API wrappers or dual state stores managing the same resource without an explicit migration plan.
- Re-implementing an existing helper inline because the agent skipped reading Section 4 of `STATE.md`.

## 4. Contract-Preservation Rules

When modifying an `ACTIVE` or unlocked module that other files import:

- **Props & Function Signatures:** Prefer additive optional fields/parameters over renaming or removing existing ones. If breaking a signature is genuinely required, run `blast-radius` first and update **every** caller in the same bounded change.
- **Return Shapes & Types:** Do not silently swap `null` vs `undefined` vs `[]`, or change error-throwing behavior into silent fallbacks.
- **Routes & Endpoints:** Preserve path names, HTTP methods, status codes, and response envelopes unless the user asks for a contract change.
- **UI Layouts & Styling Tokens:** Do not modify shared spacing scales, breakpoints, root font sizes, color tokens, or global CSS rules to fix a single component bug. Fix locally inside the offending component.
- **Database & Storage Keys:** Never rename persisted column names, localStorage keys, or serialization fields without an explicit migration path.

## 5. Root-Cause Debugging Protocol

When fixing a bug, follow this strict 4-step sequence before editing:

1. **Reproduce & Pinpoint:** State exact expected behavior vs actual behavior, the exact error/output, and the minimal trigger.
2. **Trace Origin vs Symptom:** Follow data/control flow backward to the earliest line where state diverges from contract. Separate the **root-cause file** from downstream **symptom files**.
3. **Lock Blast Radius:** List the root-cause file(s) under `IN SCOPE` and explicitly lock adjacent working files under `OUT OF SCOPE / FROZEN`.
4. **Minimal Single-Layer Fix:** Apply the smallest clean fix at the root cause. Do **not**:
   - Sprinkle speculative edits across unrelated files ("shotgun debugging").
   - Silence failures with empty `try/catch`, broad null-checks hiding invalid upstream data, or disabled linter/type rules.
   - Refactor surrounding formatting or naming in the same bug-fix commit.

If the first fix attempt fails, record **why** it failed in `STATE.md` Section 6 (`Dead Ends / Do Not Retry`) before attempting a different hypothesis.

## 6. Context Budget & Pruning Rules (`STATE.md`)

`STATE.md` exists to *prevent* context rot—it must never become a bloated transcript itself.

- **Target length:** <= 120 lines.
- **Hard ceiling:** 220 lines.
- **What to prune during `SNAPSHOT`:**
  - Narrative explanations of completed tasks.
  - Resolved bug entries (keep only if they produced a lasting invariant; move the invariant to Section 1).
  - Step-by-step command outputs and raw logs.
- **What to ALWAYS keep:**
  - Section 1 (`Non-Negotiable Invariants`).
  - Section 2 (`FROZEN` table with exact paths and lock hashes).
  - Section 4 (`Existing Symbol & Utility Registry` — one concise row per reusable capability).
  - Section 6 (`Dead Ends / Do Not Retry` — prevents repeating failed work in fresh chats).
  - Section 7 (`Next Single Action` — exactly one executable step).

## 7. Multi-Session Handoff Protocol

When switching chats, hitting context degradation warnings, or handing off to another agent:

1. Run `SNAPSHOT` mode and validate `STATE.md` via `check-state`.
2. Ensure the first instruction in the next session is simply: *"Read `STATE.md` first, run `PRE-EDIT`, and execute only Section 7 (`Next Single Action`)."*
3. In the fresh session, never rely on memory from prior summaries when `STATE.md` and actual files on disk can be verified directly.
