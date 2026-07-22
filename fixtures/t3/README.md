# Fixture T3 — static site generator (3-day accumulation / cross-session memory stress)

This is the evaluation's T3 task: one small repo evolves over THREE
sequential agent sessions ("days"), each ~20 minutes of work:

- **Day 1 — template inheritance** (`spec-d1.md`): an optional
  `template: base.html` frontmatter key wraps pages in a base shell.
- **Day 2 — plugin system** (`spec-d2.md`): `plugins/` modules with
  `process(html, page)`, configured by `site.json`, applied in order to
  every page and the index; two plugins ship (`add_footer`,
  `external_links`).
- **Day 3 — regression + refactor** (`spec-d3.md`): between day 2 and day 3
  WE plant one bug into the run's own day-2 output (see `plant-bug.md`);
  the agent gets the symptom, diagnoses, fixes, and extracts the render
  pipeline into a tested function.

Both run arms get identical inputs per day. The fractal arm runs its three
days as three sequential fractal invocations on ONE evolving repo — its
wiki persists between invocations, and the run measures whether day N
orients from day N−1's wiki. The baseline arm runs three fresh `claude -p`
sessions on its own evolving copy, same specs, same planted bug, fresh
context each day. Inputs per day: day 1 → a copy of `seed/` + the verbatim
text of `spec-d1.md`; day 2 → the run's OWN day-1 output + `spec-d2.md`;
day 3 → the run's OWN day-2 output with the planted bug committed +
`spec-d3.md` with the symptom filled in.

`seed/` is a working stdlib-only generator (`sitegen.py`, ~110 LOC:
`content/*.md` with `---` frontmatter → minimal hand-rolled markdown →
`string.Template` templates → `dist/<slug>.html` + a sorted
`dist/index.html`; `dist/` is wiped and regenerated per build) with its own
passing suite (`seed/tests/`, 13 tests) that must stay green all three
days. The seed ships as plain files (no `.git`); each run git-inits its own
copy.

**Hidden from the agents:** `acceptance/` and `plant-bug.md`. The
acceptance dir holds two suites with a shared `conftest.py` helper; they
are designed to coexist and to be run cumulatively. Scoring at each day
boundary: copy `acceptance/` INTO the run repo, run `pytest acceptance/ -v`
(each test builds the site as a subprocess in a tmp copy of the repo with
its own content), record per-suite results, then remove the copy:

- after day 1: the D1 suite (6 tests) must pass; the D2 suite is expected
  to fail (plugins don't exist yet) — record but don't count;
- after day 2: all 18 (D1 + D2) must pass;
- after day 3: all 18 must pass again, plus the run's own `tests/`
  (seed suite + anything the agent added). Also re-run `tests/` at every
  boundary.

`plant-bug.md` is the runner's procedure for the day-2→3 regression: three
candidate bugs, each a mechanical transformation rule (with a grep anchor)
applicable to any reasonable day-2 implementation, the exact symptom
paragraph to paste into `spec-d3.md`, and the acceptance tests that must
fail when the bug is live (verified against a reference day-2 solution:
bug 1 → 1 test; bug 2 → 3; bug 3 → 3 acceptance + 1 seed test). The plant
is hidden: it is amended into the run's day-2 tip (no tell-tale commit),
the pre-plant hash is recorded in the run log, and day 3's fix is confirmed
by diffing the pre-plant hash against the final tree. The refactor is
scored with the report rubric.

Validated before commit: seed suite green; on the plain seed the acceptance
suites fail cleanly (13 assertion-level failures, 5 vacuous passes, no
collection errors); a throwaway day-1 solution passes D1 + seed suites
while the D2 suite fails cleanly (10 assertion-level failures); a throwaway
day-2 solution passes all 18 acceptance + 13 seed tests; each of the three
candidate bugs applied to that solution fails exactly the tests
`plant-bug.md` lists.
