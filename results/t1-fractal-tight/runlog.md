# Run Log — t1-fractal-tight

> Copy this file per run and fill during/immediately after the run. One page.
> Run IDs: t1-base, t1-fractal-tight, t1-fractal-loose, t2-base, t2-fractal-tight,
> t3-base-d1, t3-base-d2, t3-base-d3, t3-fractal-d1, t3-fractal-d2, t3-fractal-d3.
> Crash classes defined in `report/rubric.md` §4.5.

## Identity

- Run ID: t1-fractal-tight
- Date: 2026-07-23
- Arm: fractal-tight
- Task + fixture seed commit: T1 devkit CLI / worktree seed `e9c51cf` (main repo seed `65a5efa`)
- Model: poolside/laguna-s-2.1[1m] (both arms; disclosed as such in REPORT.md)

## Caps (fractal arm; write "n/a" for baseline)

- max-depth: 2 | max-children: 3 | max-iters/node: 20 | run timeout: 30m (`--timeout 30m`)
- other: `--provider openrouter --model poolside/laguna-s-2.1 --step-retries 1` (no `--max-cost` — poolside unpriced in LiteLLM)

## Wall-clock

- Start (local): 2026-07-23 ~05:10
- End (local): 2026-07-23 ~05:40
- Elapsed: 1802 s (30-min node cap hit)
- Ended by: hard stop (30-min node timeout)

## Results

- Acceptance: passed/total = 14/14 (scored on committed worktree source `b923fed`; see Crashes)
- Failing tests: none
- Wiki snapshot (T3 runs): n/a

## Efficiency (from session rehydration — cost_usd is null, poolside unpriced)

- Reconstructed cost: ~$6.60 (145929 in / 113327 out / 3.58M cache-read at baseline's effective ~$25/M non-cache rate)
- vs t1-base: 2.3× non-cache tokens for the same devkit output (fractal's 6-step pipeline + skill injection overhead)
- git worktree main.main: 1 agent commit (b923fed), 16 files changed, +1559/-2 LOC vs seed

## Tree behavior

- node_count: 1 (main.main only) | max_depth: 1 | total_iters: 1 | spawn_events: 1 (root's own)
- 0 children spawned — the root built all 4 modules itself in one iteration (did not split)
- node_statuses: main.main = exited

## Memory/wiki

- wiki_present: True, 1 page (fractal seeded wiki/_index.md)
- No wiki pages written by the agent (task completed in iter 1 before any wiki use)

## Interventions (target: 0 — log every one; all are disclosed in REPORT.md)

Count: 1

| # | Time | What happened | What I did | Why it was unavoidable |
|---|------|---------------|------------|------------------------|
| 1 | ~05:39 | User asked "whats going on?" mid-run; the interruption propagated as `[Request interrupted by user]` into the fractal node's claude session, killing EXECUTE | None (passive monitoring only) | User-initiated check-in; not a steering action |

## Crashes

Count: 1

| # | Time | Symptom | Class | Recovered? How |
|---|------|---------|-------|----------------|
| 1 | ~05:39 | EXECUTE step exited 1 ("agent error (exit 1); unpriced"); node status `exited` | environment (interruption) | N/A — agent had already built all 4 modules + committed b923fed before the interruption; acceptance suite passes 14/14 on the committed source |

## Free observations

- Spawns: the root did NOT split the separable task into per-module children — it built everything in one iteration. This is a real tree-shape data point (fractal's delegation decision on T1).
- poolside's SYNC/PLAN orientation took ~12 min (heavy reading of wiki + fractal/wiki/radio/memory skills + NODE.md) before EXECUTE began producing files. Baseline (no fractal context) built in 7 min.
- The autonomy directive (fixtures/_directive.txt) suppressed plan-and-stop — the agent built all modules, just slowly.
- "unpriced" in the EXECUTE error is fractal's cost-tracking note (poolside not in LiteLLM table); it does NOT indicate a real failure — the agent's exit 1 was from the user interruption.
- The 30-min node timeout is tight for poolside + fractal's overhead. A 60-min cap would likely let iter 1 complete (tests + self-commit) cleanly.
