# Status and Evidence (RequireJS 2.1 edition)

Three states: **Verified by execution**, **Statically checked**, **Not run**. Host: Windows 11, Python 3.14.11, Microsoft Edge Edg/159.0.4402.72. No Node.js, npm, JDK or git. Run date: 2026-12-21.

## Verified by execution
| Item | Command | Result |
| --- | --- | --- |
| App UI against the live backend, with the build step **emulated in Python** | `scripts/test.ps1 -Browser <msedge>` | 27 of 27 checks: login (wrong password, empty), customer search and detail, quote form validation, client estimate equal to the backend rating, quote created (database check), agent cannot bind, underwriter binds and activates (database check), sign out, server-unreachable message, no JavaScript errors |
| Source and configuration vs live backend | `python -W ignore -I tools/qa/contract-check.py` | 9 operations plus login/logout match backend routes, arguments and fields; PASS |
| The checker can fail | `... contract-check.py --mutate` | 22 of 22 deliberate breakages caught |
| Backend tests | `scripts/test.ps1` | 78 tests OK (25.0 s) |

## Statically checked (not a build)
Same contract script, text rules only: rating constants and tables equal the backend's; claim machine; permission names; module member existence and arity; every `data-act` has a handler; every DOM id exists; build wiring (`build.js` (r.js optimizer) and `package.json`; `web/js/main.js` is the `data-main` entry); exact version pins; ES5-only; bracket balance.

## Not run
the r.js optimizer (`build.js`), `uglify2` optimisation, source maps. Also not run: real phones, other browsers.

**Not claimed:** that the real RequireJS produces the same output as the emulation, that the pinned versions install and work together, or that the app behaves the same after a real minification.

## Defects found and fixed during the build
Checker and test defects only: a response-field mutation used a name the key regex cannot see (mutation replaced); the emulator was first looked up in the wrong folder. No application defect surfaced.

## Size (`scripts/count-loc.ps1`, run after the last source edit)
Application + tests code lines **3123** = client 485 + shared Python backend 1701 + tests 937. QA tooling 605; SQL 99; PowerShell 115; project files 29. The client is 485 lines, far below the ~10,000 default: it is a compact quote desk (9 backend operations) built to show the build tool, nothing was padded.

## Seed counts
`setup.ps1` was run on the earlier editions of this backend (120 customers, 140 policies, 36 claims, 118 invoices, 12 users); the backend is identical here.

## Publication readiness (2026-12-21)
`scripts/publish-check.ps1`: **0 problems, 0 warnings** (no LICENSE file, by the owner's choice, reported as a note only). The same scanner was mutation-tested on the earlier editions (6 planted leaks, all caught).
**Not covered:** git history (no git repository exists here); a manual read of every document.
**Before pushing:** run `./scripts/publish-check.ps1`; create the GitHub repository **private first**.
