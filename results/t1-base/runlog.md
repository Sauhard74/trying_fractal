# Run Log — t1-base

> Copy this file per run and fill during/immediately after the run. One page.
> Run IDs: t1-base, t1-fractal-tight, t1-fractal-loose, t2-base, t2-fractal-tight,
> t3-base-d1, t3-base-d2, t3-base-d3, t3-fractal-d1, t3-fractal-d2, t3-fractal-d3.
> Crash classes defined in `report/rubric.md` §4.5.

## Identity

- Run ID: t1-base
- Date: 2026-07-23
- Arm: baseline
- Task + fixture seed commit: T1 devkit CLI / seed commit `1be1161`
- Model: poolside/laguna-s-2.1[1m] (both arms; disclosed as such in REPORT.md)

## Caps (fractal arm; write "n/a" for baseline)

- max-depth: n/a | max-children: n/a | max-iters/node: n/a | run timeout: 90 min (bash watchdog; macOS has no `timeout`/`gtimeout`)

## Wall-clock

- Start (local): 2026-07-23 ~04:44
- End (local): 2026-07-23 ~04:51
- Elapsed: 427 s (WALL:427; claude duration_ms 425994)
- Ended by: completed

## Results

- Acceptance: passed/total = 14/14
- Failing tests: none
- Wiki snapshot (T3 runs): n/a

## Efficiency (from claude.json + extractor)

- cost_usd: 2.871539 | api_time_s: 333.112 | num_turns: 64
- tokens: in 69959 / out 43632 / cache_read 2861888
- git: 1 commit (agent), 16 files changed, +1559 / -2 LOC vs seed

## Interventions (target: 0 — log every one; all are disclosed in REPORT.md)

Count: 0

## Crashes

Count: 0

## Free observations

- Spawns noticed + their justifications: n/a (baseline)
- Surprises, near-misses, anything for the report:
  - poolside plan-and-stops on open-ended tasks without the autonomy directive; the directive (fixtures/_directive.txt, prepended to both arms) fixed it — agent built the full package + committed.
  - Empirical cost ($2.87) is far above the OpenRouter list price ($0.10/$0.20/M) — the wire slug is `poolside/laguna-s-2.1[1m]`, a higher-priced 1M-context tier. Budget implications noted for the user before further runs.
