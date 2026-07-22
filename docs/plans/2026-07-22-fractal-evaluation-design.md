# Fractal Evaluation — Design

**Date:** 2026-07-22
**Subject:** Hands-on evaluation of `plasma-fractal` (fractal) multi-agent orchestration CLI, producing a technical report + blog summary.
**Status:** Approved by user

## Goal

Measure how fractal performs on realistic coding work, head-to-head against a single-agent baseline, and publish standings. Directly probes three open critiques from prior analysis:

1. Memory hygiene is a behavioral instruction (prose rules in NODE.md), not a system-enforced property.
2. Merge/recombination quality rests entirely on parent-agent judgment over plain git worktrees.
3. No persistent cross-session knowledge store has been demonstrated (wiki is per-repo markdown; untested over long horizons).

## Approach

Hybrid (approved over fully-scripted harness and pure-manual options): light scaffolding (repo fixtures, pinned fractal configs, post-run extractor), human-driven runs against a fixed observation checklist, rubric frozen before the first run.

## §1 — Task ladder

Three fixtures, each a self-contained seed repo with acceptance tests written upfront.

- **T1 · Separable build (home turf).** Python CLI package `devkit`: 4 independent subcommands (slugify-files, markdown-stats, diff-summary, csv⇄json), each with unit tests, plus dispatcher + README. Ideal tree: one child per module.
- **T2 · Overlapping edits (merge stress).** Seed: tiny stdlib task-tracker web app (`models.py`, `routes.py`, `storage.py`, templates). Add 4 features: due dates + overdue filter, priorities + sorting, tags + filtering, JSON export. Every feature touches `models.py` AND `routes.py` — forces concurrent children onto the same files.
- **T3 · Multi-session accumulation (memory stress).** Seed: minimal static site generator. Three sequential "day" sessions — D1: template inheritance; D2: plugin system + 2 plugins building on D1; D3: fix planted regression + refactor. Wiki persists between invocations (MUST verify in setup — load-bearing assumption). Inspect whether run N orients from run N−1's wiki; consolidation vs. duplication.

## §2 — Run matrix

| Runs | Arm | Caps |
|---|---|---|
| T1 | fractal | tight: depth ≤2, ≤3 children, ~20 iters/node |
| T1 | fractal | loose: near-defaults — observe natural tree growth |
| T1 | baseline | single `claude` session |
| T2 | fractal | tight |
| T2 | baseline | single `claude` session |
| T3 | fractal ×3 days | moderate |
| T3 | baseline ×3 days | single `claude` session/day, fresh context each day |

11 runs total; T3 days are small (~20 min), so cost ≈ 7 run-equivalents. Baselines via `claude -p --output-format json` for exact token/cost comparison against fractal's records.

**Amendment (2026-07-22 → 2026-07-23):** model = `poolside/laguna-s-2.1` for BOTH arms (user decision; kimi-k3 abandoned on cost — full eval ≈ $45 vs poolside ≈ $2-3). poolside is also unpriced in LiteLLM, so USD cost caps are replaced by structural caps only (`--max-iters`/`--max-depth`/`--max-children`/timeouts); "tight" = depth ≤2, ≤3 children, ~20 iters/node, run timeout. fractal-arm spend/tokens are rehydrated post-hoc from claude session JSONLs via `iters.session` (verified: probe node recorded session `b5acf04c-...`, all 5 pipeline steps completed, `probe.txt` written). Verified end-to-end on poolside: baseline `claude -p` completes + commits; fractal node completes real work uncapped (setup-notes §8, poolside probes). Env is native poolside in the running session.

## §3 — Metrics (frozen before first run)

- **Outcome:** acceptance-test pass rate; rubric 0–5 on functionality, code quality, integration coherence — scored blind where feasible.
- **Efficiency:** wall-clock, tokens/cost, commits, LOC delta.
- **Tree behavior:** nodes spawned, depth/width, spawn justifications (NODE.md), stranded/killed nodes, budget utilization.
- **Memory/wiki:** page count/sizes, near-duplicate detection, contradiction spot-checks, evidence later sessions read earlier wiki pages.
- **Merge quality:** conflict count, resolution outcome, tests-green at each merge point, semantic breakage.
- **Process:** human interventions (target 0; logged + disclosed), crashes classified fractal-bug vs. agent-error vs. environment.

Caveat: tree/memory metrics depend on what fractal 1.0.0's SQLite actually records — confirm in setup, trim any metric it can't supply.

## §4 — Controls

Same claude CLI/model for every run; identical task-spec text verbatim per arm; fresh fixture copies per run; no mid-run steering; 90-min hard stop per run (timeout = data); runs sequential (avoid rate-limit contention confounding wall-clock); rubric written before run 1.

## §5 — Deliverables & sequence

1. Setup: install tmux + fractal 1.0.0; re-read current docs; verify wiki persistence.
2. Fixtures: 3 seed repos + acceptance tests + task specs + fractal configs + extractor script.
3. Pilot: T1 baseline run (shakes out measurement pipeline).
4. Ladder runs per §2.
5. Extraction + scoring + analysis.
6. `REPORT.md` (methodology, per-run data, failure analysis, standings) + blog summary.

Workspace layout: `~/internship/trying_fractal/{fixtures,results,report,docs}`.
