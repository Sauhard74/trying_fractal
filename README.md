# Fractal Evaluation

A hands-on, head-to-head evaluation of [`plasma-fractal`](https://github.com/plasma-ai/fractal) (fractal) — a multi-agent orchestration CLI that turns one coding agent into a tree of agents — versus a single-agent baseline, on realistic coding tasks.

**Status: pilot.** Pipeline validated end-to-end; one task (T1) compared across both arms. T2/T3 (merge stress, cross-session memory) are built but not yet run.

## Headline finding (T1, separable build)

On a cleanly-separable build task — the case fractal's tree-spawning is designed for — **both arms produced a correct package (14/14 hidden acceptance tests each), but the fractal arm cost ~2.3× the tokens and never split the work into children.** The root node built all four modules in one iteration: orchestration overhead without the tree's payoff. One task, one arm each — a validated starting point, not a verdict.

📄 Full writeup: **[report/REPORT.md](report/REPORT.md)**

## What's here

| Path | What |
|---|---|
| `report/REPORT.md` | The pilot technical report (methodology, results, findings) |
| `fixtures/` | 3 task fixtures (T1/T2/T3) — seed repos + hidden acceptance suites + specs, reference-validated |
| `tools/extract.py` | Run-metrics extractor (28 tests): tree/wiki/git metrics + cost/token rehydration from session transcripts |
| `docs/run-ops.md` | How to run the evaluation |
| `docs/setup-notes.md` | Verified fractal 1.0.0 capability notes (CLI, SQLite schema, wiki persistence, cost-tracking caveats) |
| `docs/plans/` | Design doc + implementation plan |
| `results/` | Run logs + extracted per-run JSON |

## Reproduce

Model under test (both arms): `poolside/laguna-s-2.1[1m]` via OpenRouter, claude CLI 2.1.217, plasma-fractal 1.0.0. See `docs/run-ops.md` and `docs/setup-notes.md`.

## Notable process findings (in the report)

- The test model needs an **autonomy directive** or it plan-and-stops without acting.
- The OpenRouter anthropic gateway bills a **`[1m]` 1M-context premium** — list prices don't apply (~7× higher).
- For models unpriced in fractal's LiteLLM table, **session-transcript rehydration** is the only reliable cost source.
