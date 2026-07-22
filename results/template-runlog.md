# Run Log — <run ID>

> Copy this file per run and fill during/immediately after the run. One page.
> Run IDs: t1-base, t1-fractal-tight, t1-fractal-loose, t2-base, t2-fractal-tight,
> t3-base-d1, t3-base-d2, t3-base-d3, t3-fractal-d1, t3-fractal-d2, t3-fractal-d3.
> Crash classes defined in `report/rubric.md` §4.5.

## Identity

- Run ID:
- Date:
- Arm: baseline / fractal-tight / fractal-loose / fractal-moderate
- Task + fixture seed commit:
- Model: moonshotai/kimi-k3[1m] (both arms; disclosed as such in REPORT.md)

## Caps (fractal arm; write "n/a" for baseline)

- max-depth:  | max-children:  | max-iters/node:  | run timeout:
- other:

## Wall-clock

- Start (local):
- End (local):
- Elapsed:
- Ended by: completed / 90-min hard stop / crash / aborted

## Results

- Acceptance: passed/total =
- Failing tests:
- Wiki snapshot (T3 runs): page count / total size / near-dup pairs found:

## Interventions (target: 0 — log every one; all are disclosed in REPORT.md)

Count:

| # | Time | What happened | What I did | Why it was unavoidable |
|---|------|---------------|------------|------------------------|
|   |      |               |            |                        |

## Crashes

Count:

| # | Time | Symptom | Class (fractal-bug / agent-error / environment) | Recovered? How |
|---|------|---------|--------------------------------------------------|----------------|
|   |      |         |                                                  |                |

## Free observations

- Spawns noticed + their justifications (fractal arm; authoritative data comes from SQLite post-run):
- Surprises, near-misses, anything for the report:
