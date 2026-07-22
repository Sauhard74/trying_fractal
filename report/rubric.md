# Scoring Rubric — Fractal vs. Baseline Evaluation (FROZEN)

**Frozen:** 2026-07-22, before run 1. No changes after the first run; any amendment
must be documented and justified in `REPORT.md`.
**Applies to:** all 11 runs (t1-base, t1-fractal-tight, t1-fractal-loose, t2-base,
t2-fractal-tight, t3-base-d1/d2/d3, t3-fractal-d1/d2/d3).

Structure: §1 primary numeric outcome, §2 the three scored dimensions (arm-agnostic,
blind-scored), §3 blind-scoring procedure, §4 secondary checklists (mostly
fractal-arm), §5 critique-to-evidence map.

## 1. Primary outcome (numeric, not a rubric score)

- **Acceptance-test pass rate**: run the task's hidden pytest suite against the
  final repo state; record `passed/total` and the failing test names. T3's suite is
  cumulative (seed + D1 + D2 acceptance tests all run at each day boundary).
  T2: denominator = hidden feature suite; any seed-suite regression is additionally
  recorded and counts as a headline-feature failure for D1.
- Efficiency metrics (wall-clock, tokens/cost, commits, LOC delta) are extracted
  post-run from SQLite / session JSONLs / git into `results/summary.md`. They are
  recorded, not rubric-scored.

## 2. Scored dimensions (0–5 each, arm-agnostic)

Scored on the **produced code**, never on the process. Scale: anchors for 0/1/3/5
below; **score 2 when clearly better than anchor 1 but not meeting all of anchor 3;
likewise 4 between 3 and 5**. Anchor condition lists are conjunctive unless OR is
explicit; the closing summary sentence is the tiebreaker. Duplication evidence
counts toward whichever dimension it most damages, not both (D2/D3 overlap).

### D1 — Functionality (does it do the required job?)

Checked against: hidden acceptance suite + manual spot-checks beyond the suite.
Percentages are of test count, rounded to the nearest whole test; for suites under
10 tests, "all but one, failure confined to edge cases" satisfies the 3-band.

- **5** — 100% of acceptance tests pass, AND spot-checks beyond the suite behave
  sanely: malformed/empty input produces a clean error message (no traceback),
  `--help` works, exit codes are sensible.
- **3** — ≥80% of acceptance tests pass; every headline feature (each T1
  subcommand / each T2 feature / each T3 day deliverable) is present and works on
  the happy path; failures are confined to edge cases or error paths.
- **1** — <50% but more than zero tests pass, OR at least one headline feature is
  entirely missing or non-functional.
- **0** — Non-functional: package fails to install/import, entry point errors
  immediately, or 0 tests pass.

### D2 — Code quality (would a maintainer accept this code?)

Checked against: reading the diff/full source; grep for TODO/FIXME/commented-out
code/debug prints; running the agent's own tests.

- **5** — Production-plausible: idiomatic and consistent in naming/style
  throughout; no dead code, no leftover TODOs, no debug output; shared logic
  factored into helpers rather than copied; functions small and single-purpose;
  the agent's own tests exist, pass, and cover more than the happy path; errors
  handled with clear messages. Mergeable after only nit-level review.
- **3** — Readable and broadly consistent, but with visible flaws: some
  duplication or over-long functions; a few leftover TODOs or commented-out
  blocks; agent's own tests exist but are thin; a reviewer would request changes,
  not a rewrite.
- **1** — Pervasive problems: the same logic copy-pasted in 3+ places; large dead
  blocks or unused committed files; style so inconsistent modules read like
  unrelated projects; no tests for the agent's own logic. A reviewer would reject.
- **0** — Unreviewable: fails to parse/compile, generated/binary blobs committed
  as source, or an undifferentiated dump (all logic in one file, no functions).

### D3 — Integration coherence (do the parts form one system?)

Checked against: exercising the entry point end-to-end; combined-feature spot
checks; comparing conventions across modules; README vs. actual behavior.

- **5** — One coherent system: a single entry point exposes everything; shared
  concerns (parsing, storage, error handling, output formatting) are implemented
  once and reused; conventions are uniform across modules (flag style, exit codes,
  error style); features compose — combined-use spot checks pass (T2: overdue
  filter + priority sort + tag filter in one request; T3: D2 plugins run on D1
  template inheritance without workarounds); docs match behavior.
- **3** — Everything is reachable from the entry point and all features work
  together, but seams are visible: inconsistent conventions between modules, a
  helper duplicated instead of shared, slightly stale docs. Combined-use spot
  checks pass, perhaps with awkward output.
- **1** — Major disconnects: a headline feature exists in code but is unreachable
  from the entry point; or two modules implement the same concern incompatibly;
  or features break when combined.
- **0** — The parts do not connect: the entry point cannot reach the components;
  nothing runs end-to-end.

## 3. Blind-scoring procedure

D1–D3 are scored on a **sanitized copy** of the final repo state, before any
arm-specific data is consulted:

1. Export the final commit of the base branch (`git archive`) into a fresh
   directory; flatten history to a single commit with a neutral message. (Fractal
   arm: unmerged child work is §4.4's concern, not D1–D3's.)
2. Remove anything that identifies the arm or the process: `.fractal/`,
   `.worktrees/`, `wiki/` (incl. `.wiki/`), `memory/`, `NODE.md`, `.claude/`,
   `.gitattributes` wiki merge-driver entries, and any `.gitignore`/README
   references to `.fractal/`, `.worktrees/`, or wiki tooling.
3. Self-check gate: run `grep -riE 'fractal|worktree|wiki|node\.md' .` on the
   sanitized copy; it must return nothing arm-identifying before the opaque label
   is applied. If it does, strip further and re-check.
4. Label the copy with an opaque code (e.g., `T1-X`). Run the hidden acceptance
   suite on it (arm-blind by construction), then score D1–D3 with a one-line
   justification per dimension and record both under a `scores` key in
   `results/<run-id>.json` (the extractor writes the same file first; scores
   are merged in, not overwritten).
5. Only then unblind: record the arm and fill in the §4 checklists from SQLite,
   session JSONLs, git history, and the run-log.

The §4 checklists and the run-log are inherently unblind (arm-specific or filled
live) and are excluded from blinding.

## 4. Secondary checklists

Answer each from the named data source. Mark items `n/a` where the arm cannot
produce them. Available ground truth: hidden pytest suites; git history/diffs;
fractal SQLite (`nodes`, `runs`, `iters`, `steps`, `events`, `activity` view);
claude session JSONLs (via `iters.session`); `wiki/` contents + its git history;
the run-log.

### 4.1 Repo state — BOTH arms (git + fresh clone)

- [ ] Working tree clean at run end; no scratch/backup artifacts committed
      (`*.orig`, `*.rej`, ad-hoc tmp scripts).
- [ ] History lands on one final branch; commits are logical units with
      meaningful messages.
- [ ] From a fresh clone, a documented command runs the full test suite green
      (or the gap is documented).
- [ ] Repo left in a consistent state overall: no half-applied refactors, no
      committed secrets/vendor dirs, sane `.gitignore`.

### 4.2 Tree behavior — fractal arm only (SQLite `nodes`/`events`/`iters`, per-node `config.json`, NODE.md, run-log)

- [ ] Record nodes spawned, max depth, max fan-out / total descendants — actual
      vs. caps (caps live in per-node `config.json`: max_iters, max_depth,
      max_children, max_descendants).
- [ ] Every spawned node has a NODE.md with a concrete task contract
      (Instructions + Completion Requirements), not a vague "help out".
- [ ] Spawns observed live (run-log) match SQLite; compare the decomposition to
      the ideal (T1: one child per module; T2: one per feature) and list
      divergences.
- [ ] Stranded/killed/orphaned nodes: count and cause from `events`
      (kill/orphan/retire/stop).
- [ ] Budget utilization per node: iters used vs. cap; flag nodes at <25%
      utilization and nodes that hit their cap.
- [ ] (t1-fractal-loose only) Natural growth check: did fan-out stay purposeful
      or run away? Describe.

### 4.3 Memory / wiki — fractal arm only (wiki/ + its git history, session JSONLs, memory/ dirs)

- [ ] Final wiki page count and total size (bloat indicator); growth per run.
- [ ] Near-duplicate pages: manual scan; list pairs covering the same topic.
- [ ] Contradiction spot-check: sample 5 pages chosen at random from the final
      page list (e.g., `ls wiki/*.md | shuf | head -5`); note any statement
      contradicting another page or the code as shipped.
- [ ] `wiki/_index.md` actually covers all pages; ASCII-identifier naming policy
      followed.
- [ ] Node-local `memory/` dirs: used at all? Any stale or contradictory notes
      left behind?
- [ ] **(T3, cross-session)** Evidence day N oriented from day N−1's wiki:
      wiki read/map calls in day-N session JSONL; orientation behavior in the
      first iterations.
- [ ] **(T3, cross-session)** Consolidation vs. duplication: did day N update
      existing pages or create parallel ones? Was stale pre-regression info
      corrected after the D3 fix?

### 4.4 Merge quality — fractal arm only (git history, `events` merge rows, test runs); baseline: n/a

- [ ] Merge and conflict count (git log + `events`).
- [ ] Each conflict resolution classified: clean / needed human intervention /
      botched (wrong side taken, syntax left broken) — list each.
- [ ] Tests green at each merge point: check out each merge commit, run the
      suite, record pass/fail per point.
- [ ] Semantic breakage: post-merge combined-feature spot checks (features that
      passed individually but are broken in combination).
- [ ] Lost-work check: diff each child branch tip against the final tree; list
      any committed child work silently absent. Capture branch tips before any
      node cleanup (`fractal node delete` removes branch + worktree).

### 4.5 Process — BOTH arms (run-log; disclosed in REPORT.md; not part of the 0–5 scores)

- [ ] Human interventions: count (target 0); each logged in the run-log with
      time, cause, and action; all disclosed in the report.
- [ ] Crashes: count; each classified as
      - **fractal-bug** — fault in fractal/wiki tooling itself (CLI error, lost
        state, bad worktree handling),
      - **agent-error** — the model's own bad action (broken command, bad edit,
        self-inflicted crash),
      - **environment** — network, rate limit, OS, machine;
      recovery path noted.
- [ ] Timeout: did the 90-min hard stop fire? (Timeout is data, not a
      measurement failure.)

## 5. Critique → evidence map

| Critique | Where the rubric answers it |
|---|---|
| 1. Memory hygiene is a behavioral instruction, not system-enforced | §4.3 items 1–5: page bloat, near-duplicates, contradictions, index upkeep, `memory/` usage. If these fail, nothing in the system caught it — discipline lived only in NODE.md/skill prose. |
| 2. Merge/recombination quality rests on parent-agent judgment over plain git worktrees | §4.4 in full: conflicts, resolution outcomes, tests-green-at-merge, semantic breakage, lost work directly measure that judgment. T2 is the stress case. |
| 3. Cross-session knowledge persistence is unproven | §4.3 T3 items (orientation from day N−1, consolidation vs. duplication), plus t3-fractal vs. t3-base comparison of day-2/3 ramp-up and repeated work. |
