# Static validation (RequireJS 2.1 edition)

Run: `python -W ignore -I tools/qa/contract-check.py --mutate` (2026-12-21).

| Check | Method | Result |
| --- | --- | --- |
| Routes, argument names, required arguments | client source parsed as text vs live backend signatures | PASS (9 operations + login/logout) |
| Response fields read | every snake_case key must appear in a live reply | PASS |
| Rating constants, age and deductible tables, claim machine | client text vs backend `rules.py` | PASS |
| Permission names | must exist in the backend | PASS |
| Module member existence, call arity, `data-act` handlers, DOM ids | text rules | PASS |
| Build wiring and version pins | `build.js` (r.js optimizer) and `package.json`; `web/js/main.js` is the `data-main` entry | PASS |
| Era bans (no ES2015+), bracket balance | text rules | PASS |
| Mutations | 22 deliberate breakages | 22 of 22 caught |

**What this cannot show:** that the real RequireJS builds the project, or that any package version installs.
