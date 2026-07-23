# Fractal Evaluation — Pilot Technical Report

**Date:** 2026-07-23
**Subject:** Head-to-head evaluation of `plasma-fractal` 1.0.0 (fractal) multi-agent orchestration CLI vs. a single-agent baseline.
**Status:** **Pilot** — pipeline validated end-to-end; one task (T1) compared across both arms. T2/T3 deferred on budget grounds (see §8).
**Model under test (both arms):** `poolside/laguna-s-2.1[1m]` via OpenRouter, claude CLI 2.1.217, plasma-fractal 1.0.0.

---

## 1. TL;DR

On a cleanly-separable build task — the case fractal's tree-spawning is designed for — **both arms produced a correct package (14/14 hidden acceptance tests each), but the fractal arm cost ~2.3× the tokens and did not split the work into children at all**: the root node built all four modules itself in a single iteration, accruing orchestration overhead with none of the tree's payoff. The measurement pipeline (hidden acceptance suites, cost/token extraction, tree/wiki metrics) works end-to-end and is reusable for the remaining tasks. This is one task, one arm each — a validated starting point, not a verdict.

---

## 2. Scope & honesty

| | |
|---|---|
| Tasks run | T1 (separable build): baseline + fractal-tight |
| Tasks built but not run | T2 (overlap/merge stress), T3 (3-day cross-session memory) |
| Runs completed | 2 |
| Why so few | Budget. Effective model cost is ~$2.87/build-run (see §7.3); the full 11-run ladder needs ~$30-40; the user capped spend |

Every number in this report comes from a real run artifact (run logs + extracted JSON in `results/`). Nothing is estimated except the fractal arm's dollar cost, which is reconstructed from session tokens at the baseline's empirically-measured rate (fractal's DB records `cost_usd: null` because the model is unpriced in LiteLLM — see §7.3).

## 3. Methodology (the reusable apparatus)

**Task ladder.** Three fixtures, each a self-contained seed repo with hidden acceptance tests written and validated upfront:
- **T1 — Separable build (fractal's home turf):** build a Python CLI `devkit` with 4 independent subcommands (slugify, mdstats, diffsummary, csv⇄json) + tests + README. Clean module seams — an "ideal" tree has one child per module.
- **T2 — Overlap stress:** extend a stdlib task-tracker web app with 4 features that all touch `models.py` + `app.py` — forces concurrent children onto the same files (tests merge recombination).
- **T3 — Memory stress:** a static site generator evolved over 3 sequential "day" sessions; the per-repo wiki persists between invocations (tests cross-session knowledge).

**Acceptance suites are hidden** from the agents (copied in only at scoring) and validated against a reference solution (pass) and the seed (clean fail). T1 = 14 tests, T2 = 16 + 7 regression, T3 = 18 + 13 seed, with three planted-regression candidates each verified to trip exactly the claimed tests.

**Arms.** Same model, same gateway, identical task text (spec + a shared autonomy directive) per arm:
- **baseline:** one `claude -p --output-format json` session in the repo.
- **fractal:** `fractal node init --provider openrouter --model poolside/laguna-s-2.1 --max-iters 20 --max-depth 2 --max-children 3 --timeout 30m` (structural caps only — poolside is unpriced, so `--max-cost` is hard-refused).

**Extraction.** A custom `tools/extract.py` (28 unit tests) pulls per-run JSON: wall-clock, git stats, tree metrics (nodes/depth/iters/spawns/statuses/models), wiki snapshot, and — critically — **tokens/cost rehydrated from claude session JSONL transcripts** (last-wins dedupe by message id; naive summing overcounts ~2.4×), since fractal's `steps.cost` is null for an unpriced model.

**Controls.** Same model/CLI everywhere; identical spec text; fresh fixture copies; no mid-run steering; 90-min hard stop; runs sequential; rubric frozen before run 1.

## 4. T1 results

| Metric | baseline | fractal-tight |
|---|---|---|
| **Acceptance** | **14/14** | **14/14** (committed worktree source) |
| Wall-clock | 427 s | 1802 s (hit 30-min cap) |
| cost_usd | $2.87 (measured) | ~$6.60 (reconstructed) |
| Tokens in/out/cache | 70k / 44k / 2.86M | 146k / 113k / 3.58M |
| Non-cache tokens | 113.6k | 259.3k (**2.3×**) |
| Turns / iters | 64 turns | 1 iteration |
| Commits / files / LOC | 1 / 16 / +1559-2 | 1 / 16 / +1559-2 |
| **Tree shape** | n/a | 1 node, depth 1, **0 children** |
| Wiki | n/a | present (1 seeded page); no agent-written pages |
| Merges | n/a | none (no children) |

## 5. Findings

**5.1 On separable work, both arms deliver correct output.** 14/14 on the hidden suite each. Fractal's "home turf" task is solvable by a single agent just as well.

**5.2 Fractal costs ~2.3× the tokens for the same result.** The 6-step pipeline (SYNC/PREPARE/PLAN/EXECUTE/REVIEW/COMMIT) plus injected fractal/wiki/radio/memory skills make each node re-orient heavily: the fractal run spent ~12 min reading context before EXECUTE produced files (the baseline started building immediately). That's real orchestration tax with no offsetting win here.

**5.3 The tree didn't happen.** The root judged the 4-module build didn't need splitting and did it all in one iteration — so on the very task designed to showcase delegation, fractal behaved like a single agent wearing overhead. (A single data point; the delegation decision is model+task dependent, and T2's tighter coupling might change it.)

**5.4 The run was interrupted, but the output was still correct.** A user check-in propagated `[Request interrupted by user]` into the node's session and killed EXECUTE before test-writing/self-commit. Fractal marked the iteration "failed on EXECUTE," yet the already-committed source (`b923fed`) passes all 14 acceptance tests. Distinguishing infrastructure from outcome matters: the *code* was fine; the *process* was cut short. (Caveat: the agent-written unit tests the spec requires were not produced — an interruption artifact, noted in §9.)

## 6. The three critiques — status

| Critique (from prior analysis) | Verdict here | Evidence |
|---|---|---|
| Memory hygiene is a behavioral instruction, not system-enforced | **Inconclusive (T3 not run)** | T1's single iteration never exercised the wiki meaningfully (only the seeded `_index.md`; no agent pages, no reads) |
| Merge/recombination rests on parent judgment over git worktrees | **Inconclusive (T2 not run)** | No children spawned → no merges happened |
| Cross-session memory persistence unproven | **Inconclusive (T3 not run)** | Wiki persistence across invocations *was* verified in setup (git-tracked `wiki/` + `merge=wiki` driver), but no multi-day run tested consolidation |

The pilot answers none of the three core questions — it only established that the apparatus works and that T1 doesn't favor fractal. The interesting claims all live in T2/T3.

## 7. Technical discoveries (beyond the comparison)

**7.1 Fractal's internals (verified by probing, not docs).** Run = `fractal node init` + `node start` (no `run`/`launch` subcommand). Per-node git worktree at `.worktrees/<dotted-branch>/`, branch `main.<child>`. Central SQLite at `.fractal/main/.db` (WAL) with `nodes/runs/iters/steps/events` + an `activity` view. 6-step pipeline per iteration. Caps on `node init` (`--max-iters/--max-depth/--max-children/--max-cost/timeouts`); `--max-cost` is hard-refused for models absent from fractal's LiteLLM pricing table. The **wiki persists across invocations** as git-tracked `wiki/` with a custom `merge=wiki` driver — so cross-session knowledge travels via git, not a daemon. Real inter-node messaging (radio) with priority/replies/subscriptions.

**7.2 poolside needs an autonomy directive, or it plan-and-stops.** On open-ended tasks via `claude -p`, poolside produced a design plan then `end_turn`ed with zero tool calls. Prepending a directive ("implement the entire task now, do not present a plan, do not stop until committed") fixed it for both arms — without it, neither arm would have produced anything. This is a model-specific quirk that would silently invalidate a naive benchmark.

**7.3 The gateway bills a `[1m]` 1M-context premium — list prices don't apply.** OpenRouter lists `poolside/laguna-s-2.1` at $0.10/$0.20/M and `deepseek-chat-v3.1` at $0.25/$0.95/M, but the anthropic-compatible gateway always serves the `[1m]` tier regardless of `CLAUDE_CODE_MAX_CONTEXT_TOKENS` (verified three ways: 1M set, 164k set, unset). Effective cost is ~$2.87 for a 64-turn build (~$25/M input+output + ~$0.79/M cache), roughly 7× the list price. **This is what forced the pilot scope** and is a general gotcha for anyone benchmarking cheap models through claude.

**7.4 Session-transcript rehydration is the only reliable cost source for unpriced models.** fractal's `steps.cost` is null for poolside; the DB records session ids (`iters.session`/`steps.session`) pointing at claude JSONL transcripts, from which usage can be summed with last-wins dedupe. Documented in `tools/extract.py`.

## 8. What's ready to continue (T2/T3 apparatus is built)

Everything for the full ladder exists and is reviewed: T2 fixture (overlap stress) and T3 fixture (3-day memory) with validated acceptance suites and planted-regression procedures; the extractor; run-ops; a frozen rubric. The only blocker is budget (~$30-40 for the remaining 9 runs). Resuming = run T2 (base+fractal) and T3 (3-day×2 arms) per `docs/run-ops.md`, extract, score, and the three critiques in §6 become answerable.

## 9. Limitations

- **One task, one arm each.** No statistical power; the tree-shape and cost findings are single observations.
- **Model confound:** poolside's slowness (~7 min/build baseline) + fractal's per-step overhead caused the 30-min timeout; a faster model might complete fractal runs cleanly and change the tree behavior.
- **The fractal run was interrupted** (user check-in) before test-writing/self-commit — its 14/14 is on committed source, and the spec-required agent unit tests were never written (an artifact, not a quality signal).
- **Model identity:** `poolside/laguna-s-2.1[1m]` on both arms (disclosed); absolute costs are model-conditional, though the *relative* arm comparison holds.
- **Deepseek was evaluated as an alternative and rejected** — same `[1m]` premium (~$6/M effective), no budget relief.

## 10. Verdict

Fractal's **orchestration layer is real and thoughtfully built** — worktree isolation, structural budget bounding, a genuine inter-node messaging protocol, a persistent git-backed wiki, and per-iteration cost/step accounting. On the evidence of one separable task, however, it's **orchestration tax without a multiplier**: a single agent matched its output at less than half the token cost, and the tree never materialized. The claims that would justify the overhead — coordination under overlap and cross-session memory — remain untested, by us and (publicly) by anyone else. At 1.0 with ~40 commits and a single maintainer, it's a well-engineered idea worth watching, not yet a demonstrated win.

## 11. Appendix

- **Run IDs:** `t1-base` (baseline), `t1-fractal-tight` (fractal). Artifacts: `results/t1-base/{runlog.md,claude.json,repo}`, `results/t1-fractal-tight/{runlog.md,repo}`, extracted JSON `results/t1-base.json`, `results/t1-fractal-tight.json`.
- **Model:** `poolside/laguna-s-2.1[1m]`, OpenRouter gateway, claude CLI 2.1.217, plasma-fractal 1.0.0, tmux 3.7b, Python 3.13.5 (anaconda), macOS arm64.
- **Repro:** `docs/run-ops.md` (seed setup, baseline launch, fractal launch, scoring, extraction). Autonomy directive: `fixtures/_directive.txt`. Fractal probes: `docs/setup-notes.md` §8.
- **Baseline launch:** `claude -p "$(cat fixtures/_directive.txt fixtures/t1/spec.md)" --output-format json --dangerously-skip-permissions`.
- **Fractal launch:** `fractal node init main --provider openrouter --model poolside/laguna-s-2.1 --max-iters 20 --max-depth 2 --max-children 3 --timeout 30m --agent claude` (NODE.md = directive + spec), then `fractal node start main.main`.
