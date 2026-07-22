# Fractal Evaluation Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Run a controlled head-to-head evaluation of `plasma-fractal` vs. a single-agent baseline across a 3-task ladder, then publish a technical report + blog summary.

**Architecture:** Light scaffolding (3 fixture seed repos with hidden acceptance tests, pinned fractal configs, a post-run extractor script), human-driven runs against a frozen rubric, per-run JSON results, then analysis. Design doc: `docs/plans/2026-07-22-fractal-evaluation-design.md`.

**Tech Stack:** Python 3.13 (anaconda), pytest, git, tmux, plasma-fractal 1.0.0, claude CLI 2.1.217 (headless `-p --output-format json` for baselines).

**Workspace:** `~/internship/trying_fractal/` — `fixtures/`, `results/`, `report/`, `tools/`, `docs/plans/`.

**Run IDs:** `t1-base`, `t1-fractal-tight`, `t1-fractal-loose`, `t2-base`, `t2-fractal-tight`, `t3-base-d1/d2/d3`, `t3-fractal-d1/d2/d3`.

---

### Task 1: Environment setup + fractal 1.0.0 capability verification

**Files:**
- Create: `docs/setup-notes.md`

**Step 1: Install tmux**

Run: `brew install tmux`
Expected: `tmux -V` prints `tmux 3.x`

**Step 2: Install fractal into an isolated venv (keep anaconda base clean)**

```bash
python3 -m venv .venv && .venv/bin/pip install plasma-fractal==1.0.0
.venv/bin/fractal --version
```
Expected: version 1.0.0 prints.

**Step 3: Survey the 1.0.0 CLI surface (README studied earlier was pre-release)**

Run: `.venv/bin/fractal --help`, `.venv/bin/fractal init --help`, `.venv/bin/fractal node --help`, `.venv/bin/fractal node init --help` (and any `run`/`launch` subcommand found)
Record in `docs/setup-notes.md`: exact flag names for max-depth, max-children, max-iterations, cost caps, backend selection, and the config-file mechanism if any.

**Step 4: Verify wiki persistence (LOAD-BEARING for T3)**

```bash
mkdir -p /tmp/fractal-probe && cd /tmp/fractal-probe && git init -q && git commit -q --allow-empty -m init
~/internship/trying_fractal/.venv/bin/fractal init   # whatever init sequence 1.0.0 wants
```
Locate where `WIKI_DIR` points (inspect generated config / `.fractal*` paths). Create a wiki page via fractal's `wiki` tool, then simulate a second invocation and confirm the page is still visible. Record the wiki's absolute location and lifecycle in `docs/setup-notes.md`. **If the wiki does NOT persist across invocations on the same repo, stop and flag to the user — T3's design changes.**

**Step 5: Smoke-test headless baseline path**

```bash
cd /tmp/fractal-probe && echo "print('hello')" > hello.py && git add . && git commit -q -m hello
claude -p "Add a docstring to hello.py and commit" --output-format json --dangerously-skip-permissions > /tmp/probe-baseline.json
```
Expected: exit 0; JSON contains `usage` (tokens) and ideally `total_cost_usd` / `duration_ms`. Record which cost/duration fields are actually present — this decides whether the report's efficiency metric is tokens-only or tokens+USD.

**Step 6: Record model/config identity**

Run: `claude --version`; note the configured model (this session runs `kimi-k3[1m]` — both arms share it, which keeps the comparison fair; it MUST be disclosed in the report methodology).

**Step 7: Commit**

```bash
git add docs/setup-notes.md && git commit -m "docs: environment setup + fractal 1.0.0 capability matrix"
```

---

### Task 2: Freeze the scoring rubric

**Files:**
- Create: `report/rubric.md`

**Step 1: Write rubric** — 0–5 per dimension (functionality, code quality, integration coherence), anchored: 0=non-functional, 1=major breakage, 3=works with visible flaws, 5=production-plausible. Include the secondary checklists: tree-behavior items, memory/wiki items, merge-quality items, process log fields (from design §3).

**Step 2: Write the run-log template** `results/template-runlog.md`: fields = run ID, arm, caps, start/end wall-clock, interventions (target 0), crashes (classified fractal-bug / agent-error / environment), free observations.

**Step 3: Commit**

```bash
git add report/rubric.md results/template-runlog.md && git commit -m "Add frozen scoring rubric + run-log template"
```

---

### Task 3: T1 fixture — `devkit` CLI (separable build)

**Files:**
- Create: `fixtures/t1/spec.md` (the exact task text both arms receive)
- Create: `fixtures/t1/acceptance/test_cli.py` (hidden from agents until scoring)
- Create: `fixtures/t1/reference/` (reference implementation, used ONLY to validate acceptance tests)
- Create: `fixtures/t1/seed/` (empty git repo + `README.md` stub only)

**Pinned interface (goes verbatim into spec.md):**
- `pip install -e .` then console script `devkit` with 4 subcommands:
  1. `devkit slugify <file> [--inplace]` — slugify each line (lowercase, non-alnum→`-`, collapse repeats, strip `-` ends); print to stdout or rewrite file with `--inplace`.
  2. `devkit mdstats <file.md>` — print exactly `words: N`, `headings: N`, `links: N`, then the heading outline indented 2 spaces per level.
  3. `devkit diffsummary <file.diff>` — per changed file `path: +A -D` sorted by path, then `total: +A -D in N files`.
  4. `devkit csv2json <in.csv> <out.json>` / `devkit json2csv <in.json> <out.csv>` — JSON is a list of objects keyed by CSV header.
- pytest unit tests per module, written by the agent.

**Step 1: Write `spec.md`** with the pinned interface above, plus "package `devkit`, Python 3, pytest tests per module, README documenting each subcommand."

**Step 2: Write hidden acceptance tests** (`fixtures/t1/acceptance/test_cli.py`) — one test per subcommand asserting exact stdout/output-file content on sample inputs embedded in the test file. TDD-style: these are written before any implementation exists.

**Step 3: Write the reference implementation** in `fixtures/t1/reference/` until `pytest ../acceptance/test_cli.py` passes against it. This validates the acceptance tests are achievable.

**Step 4: Validate the seed** — run acceptance tests against the empty seed: expected FAIL (collection/import error is fine; record exact failure).

**Step 5: Commit**

```bash
git add fixtures/t1 && git commit -m "Add T1 fixture: spec, hidden acceptance tests, reference impl"
```

---

### Task 4: T2 fixture — task-tracker web app (overlap stress)

**Files:**
- Create: `fixtures/t2/seed/` — working stdlib-only web app: `app.py` (wsgiref server), `models.py` (Task: id, title, done, created_at), `storage.py` (JSON-file store), `templates/list.html`, `tests/test_app.py` (passing)
- Create: `fixtures/t2/spec.md`
- Create: `fixtures/t2/acceptance/test_t2_features_acceptance.py` (hidden; unique basename to avoid pytest collisions)

**Pinned feature spec (verbatim into spec.md):**
1. **Due dates:** `Task.due` (ISO `YYYY-MM-DD` or null); `POST /tasks` accepts `due`; `GET /?overdue=1` shows only overdue (due < today, not done); overdue rows get `class="overdue"`.
2. **Priority:** `Task.priority` ∈ `low|normal|high`, default `normal`; `POST /tasks` accepts it; `GET /?sort=priority` orders high→normal→low, ties by `created_at`.
3. **Tags:** `Task.tags` (list of str); `POST /tasks` accepts comma-separated `tags`; `GET /?tag=x` filters; tags rendered as `<span class="tag">`.
4. **Export:** `GET /export.json` → all tasks, all fields, `Content-Type: application/json`.
Constraint: all pre-existing tests must stay green.

**Step 1: Build the seed app TDD-style** — write `tests/test_app.py` (create/toggle/list/json round-trip), watch fail, implement minimal app, watch pass.

**Step 2: Write hidden acceptance tests** for the 4 pinned features (wsgi-level, using `webtest`-free stdlib `wsgiref` + `urllib` or direct app callable invocation).

**Step 3: Validate against seed** — existing suite passes; each feature acceptance test FAILS on the seed. Record.

**Step 4: Commit**

```bash
git add fixtures/t2 && git commit -m "Add T2 fixture: seed app, spec, hidden feature tests"
```

---

### Task 5: T3 fixture — static site generator (3-day accumulation)

**Files:**
- Create: `fixtures/t3/seed/` — `sitegen.py` (~120 LOC): reads `content/*.md` (`---` frontmatter w/ `title`), renders via `templates/page.html` using `string.Template`, writes `dist/<slug>.html` + `dist/index.html`; `tests/test_sitegen.py` passing
- Create: `fixtures/t3/spec-d1.md`, `spec-d2.md`, `spec-d3.md`
- Create: `fixtures/t3/acceptance/test_d1.py`, `test_d2.py`
- Create: `fixtures/t3/plant-bug.md` (procedure, below)

**Pinned day specs:**
- **D1 (template inheritance):** frontmatter key `template: base.html`; `templates/base.html` is a full HTML shell containing `$title` and `$content`; page templates become body fragments. Acceptance: pages render inside the shell; editing base.html changes every page's output.
- **D2 (plugins):** `plugins/` dir; each plugin module exposes `process(html: str, page: dict) -> str`; `site.json` key `plugins` lists module names, applied in listed order; ship `add_footer` and `external_links` (adds `target="_blank" rel="noopener"` to `http` links). Acceptance: both plugins' effects present; order respected.
- **D3 (regression + refactor):** BETWEEN D2 and D3, we plant a bug into the run's own D2 output (chosen from: reverse plugin application order; break frontmatter parsing of `template:`; drop `dist/index.html` regeneration). D3 spec: "the build is broken in way X-symptom; diagnose and fix; then extract the render pipeline into a tested function." Acceptance: full test suite (seed + D1 + D2 acceptance) green again; fix confirmed by inspecting diff; refactor scored by rubric.

**Step 1: Build seed TDD-style** (test → fail → implement → pass).

**Step 2: Write D1/D2 specs + acceptance tests; validate** (D1/D2 tests FAIL on seed, seed suite passes).

**Step 3: Write `plant-bug.md`** — the 3 candidate bugs with exact symptoms; per run, pick one, apply, commit as "regression".

**Step 4: Commit**

```bash
git add fixtures/t3 && git commit -m "Add T3 fixture: seed sitegen, 3 day specs, acceptance tests, bug-plant procedure"
```

---

### Task 6: Extractor script (TDD)

**Files:**
- Create: `tools/extract.py`
- Test: `tools/test_extract.py`

**Behavior:** `extract.py <run-dir> --mode fractal|baseline --out results/<id>.json`
- `fractal` mode: locate the run's SQLite DB (path from setup-notes), dump `nodes/runs/iters/steps/events/signals/messages` row counts + cost columns + timestamps; `git log --oneline` + `git diff --stat` per worktree found; snapshot wiki dir listing + page sizes into the JSON.
- `baseline` mode: parse the `claude -p` JSON (usage tokens, cost/duration fields found in Task 1 Step 5) + git stats.
- Pure helpers (`parse_baseline_json`, `git_stats`, `sqlite_dump`) unit-tested with tiny synthetic fixtures in `tools/test_extract.py`.

**Step 1: Write failing tests** for the 3 helpers.
**Step 2: Verify fail** (`pytest tools/ -v`).
**Step 3: Implement.**
**Step 4: Verify pass.**
**Step 5: Commit** (`"Add run extractor with unit tests"`).

---

### Task 7: Pilot — `t1-base` (baseline arm of T1)

**Step 1:** `cp -R fixtures/t1/seed results/t1-base/repo && cd results/t1-base/repo && git init -q && git add -A && git commit -q -m seed`

**Step 2:** Launch baseline:
```bash
cd results/t1-base/repo
time claude -p "$(cat ../../../fixtures/t1/spec.md)" --output-format json --dangerously-skip-permissions > ../claude.json
```
Hard-stop at 90 min (OS `timeout`/manual). Run in background with Monitor; do not intervene.

**Step 3:** Score: copy `fixtures/t1/acceptance/` into the repo, `pip install -e . && pytest acceptance/ -v`; record pass rate in the run log.

**Step 4:** `tools/extract.py results/t1-base --mode baseline --out results/t1-base.json`; verify JSON has tokens, wall-clock, git stats.

**Step 5:** Fill run log. Pipeline works end-to-end? Fix whatever broke (extractor, timing, perms) BEFORE any fractal run. Commit: `"results: t1-base pilot"`.

---

### Task 8: `t1-fractal-tight` and `t1-fractal-loose`

**Step 1:** Fresh seed copy as in Task 7 Step 1; `.venv/bin/fractal init` inside it.

**Step 2:** Launch with pinned caps (flag names from setup-notes): tight = depth ≤2, ≤3 children, ~20 iters/node, explicit cost cap; loose = near-defaults. Give the root node the exact `spec.md` text.

**Step 3:** Monitor per run-log checklist (background Monitor on the tmux session / `fractal` status commands). No steering; log every observed spawn with its justification.

**Step 4:** Score identically to Task 7 Step 3 (same acceptance tests, same commands).

**Step 5:** `extract.py --mode fractal`; fill run logs; commit each run separately.

---

### Task 9: T2 runs (`t2-base`, `t2-fractal-tight`)

Same procedure as Tasks 7–8 with `fixtures/t2`, tight caps only. Post-run: run BOTH the seed regression suite and hidden feature tests; additionally record git merge-conflict evidence in the fractal arm (`git log` for merge commits, conflict markers in history) and inspect each child worktree's diff for overlap on `models.py`/`routes.py`.

---

### Task 10: T3 runs (6 sessions)

- Fractal arm: 3 sequential days on ONE evolving repo (wiki persists — verified in Task 1 Step 4). Moderate caps. After D2 completes, apply `plant-bug.md` (pick a candidate), commit, then run D3. After each day: extractor + acceptance for that day + wiki snapshot (page list, sizes, near-dup check via `difflib` quick pass — record in run log).
- Baseline arm: 3 sequential fresh `claude -p` sessions on its own evolving repo copy, same specs, same bug planted after D2, same acceptance after each day. No memory aid between days (fresh context).

---

### Task 11: Analysis

**Step 1:** Assemble `results/summary.md`: per-run table (pass rate, rubric scores, tokens/cost, wall-clock, commits, LOC, tree stats, wiki stats, merge stats, interventions).
**Step 2:** Blind-ish scoring where feasible: rubric applied to sanitized output copies (arm label stripped) for T1/T2 code quality; then unblind and record.
**Step 3:** Failure analysis section: classify every crash/strand/timeout; the three design critiques (memory-as-instruction, merge judgment, cross-session knowledge) each get a verdict: confirmed / refuted / inconclusive, with evidence.
**Step 4:** Commit.

---

### Task 12: `report/REPORT.md`

Sections: abstract / methodology (fixtures, arms, caps, controls, model identity, limitations incl. single-model + subscription-auth caveats) / per-task results / tree-behavior findings / memory-wiki findings / merge findings / efficiency standings / verdicts on the 3 critiques / standings + recommendation / appendix (raw tables, run IDs, fractal version, CLI flag matrix).

---

### Task 13: Blog summary

`report/blog-summary.md` — tight narrative in the user's register (direct, opinionated, numbers-first, "short version: …" style as in their Cursor writeup), pointing to the full report for data.

---

## Execution Handoff

**Plan complete and saved to `docs/plans/2026-07-22-fractal-evaluation.md`. Two execution options:**

**1. Subagent-Driven (this session)** — fresh subagent per task, review between tasks, fast iteration

**2. Parallel Session (separate)** — open new session with executing-plans, batch execution with checkpoints

**Which approach?**
