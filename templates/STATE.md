# STATE.md — StateLock Ledger

- **Protocol Version:** 1.0
- **Updated:** YYYY-MM-DD
- **Active Milestone:** <short milestone name>
- **Verification Command:** `<exact lint/typecheck/build/test command>`
- **Manifest Path:** `.statelock/manifest.json`

## 1. Non-Negotiable Invariants
- <Stack, framework, runtime, or architectural rule that must not change>
- <Naming convention, directory boundary, or design token rule>
- <Security invariant: never hardcode or commit secret keys or credentials>

## 2. FROZEN Files & Contracts
Do NOT edit these files unless explicitly unlocked by the user in the current turn.

| Path | Locked Responsibility / Public Contract | Reason Locked | Lock SHA-256 |
| --- | --- | --- | --- |
| `<path/to/file>` | `<public exports, props, route, or schema>` | `<verified / user-approved>` | `<PENDING or sha256 prefix>` |

## 3. ACTIVE Scope (Editable Right Now)
Only these files may be modified for the current task.

| Path | Exact Allowed Change | Task Link |
| --- | --- | --- |
| `<path/to/active-file>` | `<minimal bounded edit>` | `<milestone or bug ID>` |

## 4. Existing Symbol & Utility Registry
Check this table before writing any new helper, hook, component, or service.

| Capability | Canonical File | Export / Symbol | Notes |
| --- | --- | --- | --- |
| `<what it does>` | `<path/to/file>` | `<symbolName>` | `<reuse notes>` |

## 5. Known Bugs & Root-Cause Log
| ID | Symptom | Root-Cause File (IN SCOPE) | Unrelated / Do Not Touch | Status |
| --- | --- | --- | --- | --- |
| `BUG-01` | `<expected vs actual>` | `<confirmed or TBD>` | `<FROZEN/working files>` | `OPEN` |

## 6. Dead Ends / Do Not Retry
Record approaches already tested and failed so fresh sessions do not repeat them.

- **<approach name>:** Failed because `<exact error, constraint, or conflict>`.

## 7. Next Single Action
- **Action:** <one unambiguous executable step for the next turn or session>
- **Verify With:** `<exact command or expected observable check>`

## 8. Unlock Audit Log
| Date | File Unlocked | Reason | Contract Impact | Re-Locked |
| --- | --- | --- | --- | --- |
| `YYYY-MM-DD` | `<path>` | `<user request>` | `<none / callers updated>` | `YES/NO` |
