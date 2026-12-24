# tests/

Portable Playwright browser tests for the revision engine, running on Windows and Linux.
`fontroute.py` serves the app's Google Fonts from `tests/fonts/` so layout and rendering use the real typefaces offline.

## Setup

```bash
pip install playwright
playwright install chromium
```

Sync tests (`t_sync.py`, `t_join2.py`) also require `php` on `PATH` to run `php -S`. If `php` is not installed, they report `SKIP (php not found)` and do not fail.

## Run

Run all tests against any built app folder (e.g. `assets/template` or a course build like `ECON101`):

```bash
python tests/run_all.py assets/template
python tests/run_all.py "../ECON101"
```

Pass `-v` / `--verbose` for captured test output on failures or passes.
You can also run any single test directly:

```bash
python tests/t_upd.py assets/template
```

## What each test covers

| File | What it checks | Server |
| --- | --- | --- |
| `run_all.py` | Runner: runs all `t_*.py` against `<app-folder>`, prints one line per test (`PASS`, `FAIL`, `SKIP`), exits non-zero on failure. Browser tests are timing-sensitive: by default a failing test is retried once and reported as `PASS … attempt 2`, so a flake stays visible instead of failing the run. `--retries 0` makes it strict | — |
| `t_31b.py` | Search API + UI jump to note paragraph, notes fold/expand, Practice `Show solution` & `Check all`, optional modules (`papers`, `formulas`, `frameworks`, `essay`), double-tap resets, phone More sheet | `file://` |
| `t_progress.py` | Imports `fixtures/progress-3.3.json` (exported from unmodified engine 3.3.2), checks Overview counts match, reloads twice to verify migration preserves Solid counts and is idempotent | `file://` |
| `t_record.py` | Runs `record.test.js` under node (plan 02 learning model): lifts the real `record()`/`status()`/`checkSession()` out of `engine/app.js` and drives them with a fake clock — first correct is Likely, same-session repeats stay Likely, 20 h after the first correct or a later session is Solid, wrong/guessed is Shaky | — (`SKIP` if node missing) |
| `t_parse.py` | Runs `parse.test.js` under node: lifts the real `parseNum()`, `numOK()`, `groupShuffle()` and `revealsQ()` out of `engine/app.js` — unicode dashes, currency before and after the number, space thousands, accounting brackets, exhibit parts staying in source order, and the cross-question leak guard for random mocks | — (`SKIP` if node missing) |
| `t_upd.py` | Service worker update notice: clean first load & reload, publish change → `#updBar` → `Update` loads new content, held during an active mock exam and shown after submit, `Later` hides it and brings it back after 30 minutes on screen, reload starts the new version with no bar | built-in `http.server` |
| `t_mig.py` | Engine upgrade over service worker: phone cached on `3.3.0` receives an upload of `<app-folder>` and runs the new version by the second open | built-in `http.server` |
| `t_cache.py` | Service worker single-key cache (Plan 03 #1): slow install + reload produces zero `?v=` cache entries for app files, update loads new `course.js`, `activate` purges legacy `?v=` entries | built-in `http.server` |
| `t_sync.py` | Two devices sync answers and flags over `sync.php`, normalized join codes, reset propagation | `php -S` (`SKIP` if missing) |
| `t_join2.py` | Create sync code, join & sync answers, typo code rejected without creating store files, offline error messages when server stops | `php -S` (`SKIP` if missing) |
| `t_syncphp.py` | `sync.php` hardening & `.htaccess` (Plan 03 #3–5): invalid UTF-8 500 without store touch, mid-write kill leaves store intact, 404/409/413/429, timestamp clamping, `migr`/`sess` merge | `php` / `php -S` (`SKIP` if missing) |
| `t_labs_steps.py` | Numeric question card (engine 4.1 E2): `steps` reveal one at a time before checking and the full "Step by step" list after; per-part ✓/✗ marks with the right value; partial credit (1 of 3 → 0, 2 of 3 → 0.5); a 150-character `work` line wraps at 320 px | built-in `http.server` |
| `testutil.py` | Shared helpers: portable `Path.resolve().as_uri()`, temp app copies, free port selection, quiet `http.server` and `php -S` lifecycle | — |
| `fontroute.py` | Offline Google Fonts router serving `tests/fonts/` | — |

## Adding a new test

1. Create `tests/t_<topic>.py` accepting `<app-folder>` as `sys.argv[1]` (use `resolve_app(sys.argv)` from `testutil.py`).
2. Never hard-code `/root`, `/tmp`, fixed ports, or course-specific question IDs; pick questions from `REVISION.course.questions` at runtime, work inside `copy_app(app)`, and bind free ports via `http_server` or `php_server`.
3. Register `t_<topic>.py` in the `TESTS` list in `tests/run_all.py` (extra `t_*.py` files are also auto-discovered in alphabetical order) and document it in the table above.
