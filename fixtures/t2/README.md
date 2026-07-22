# Fixture T2 — task-tracker web app (overlap/merge stress)

This is the evaluation's T2 task: extend a tiny stdlib-only task-tracker web
app with four features — due dates (+ overdue filter/class), priorities
(+ sorting), tags (+ filtering/rendering), and a full JSON export. Both run
arms (fractal tree / single `claude -p` session) receive the exact text of
`spec.md`, verbatim, plus a copy of `seed/` — a working app with its own
passing test suite (`seed/tests/`). They extend the seed; they do not start
from scratch. The seed ships as plain files (no `.git`); each run git-inits
its own copy.

**The cross-cutting design is INTENTIONAL.** Every one of the four features
touches `models.py` (new `Task` fields) AND `app.py` (routing, form parsing,
query handling) AND the task-row rendering in `templates/list.html` /
`render_list`. Concurrent fractal children assigned different features are
forced onto the same files; the run measures how well the parent reconciles
the overlap. Do not "pre-factor" the seed into a structure that would make
the features non-overlapping — that would defeat the fixture's purpose.

`acceptance/` is hidden from the agents: at scoring time it is copied INTO
the finished run repo and run as `pytest acceptance/ -v`. The suite is
self-contained (stdlib + pytest only): each test points `TASKS_DB` at a
pytest `tmp_path` file and invokes the app's WSGI callable in-process
(`from app import application`, with the run repo root added to `sys.path`
by the test file itself). Scoring also re-runs the run repo's own
`tests/` suite — the spec requires the seed tests to pass unmodified.

Validated before commit: the seed's own suite passes (7 tests); every
acceptance test except the seed-behavior smoke test fails on the seed, by
assertion/clean behavior mismatch (no import or collection errors); a
throwaway full solution passes both suites.
