# Run Operations

Reference for executing the 11 evaluation runs consistently. Model: `poolside/laguna-s-2.1`
(both arms; env-pinned in the running session). macOS has no `timeout`/`gtimeout`
→ use the bash watchdog pattern.

## Per-run layout

```
results/<run-id>/
  repo/            # the working repo (seed copy + agent output)
  claude.json      # baseline arm only: claude -p --output-format json output
  claude.err       # baseline arm stderr + EXIT:/WALL: lines
  runlog.md        # filled during/after the run
results/<run-id>.json   # extractor output (do NOT extract before this exists)
```

## Seed setup (every run)

```bash
cd /Users/sauhardgupta/internship/trying_fractal
mkdir -p results/<run-id>
rm -rf results/<run-id>/repo
cp -R fixtures/<task>/seed results/<run-id>/repo
cd results/<run-id>/repo
git init -q && git add -A && git commit -q -m seed
echo "seed commit: $(git rev-parse --short HEAD)"   # record in runlog; base for git_stats
```

## Autonomy directive (applied to BOTH arms identically)

`fixtures/_directive.txt` is prepended to the task spec for every run. It
suppresses poolside's plan-and-stop quirk (it plans then `end_turn`s without
acting) so the comparison measures fractal's orchestration, not whether the
model asks for confirmation. Baseline: directive+spec as the `-p` prompt.
Fractal: directive+spec in the NODE.md `## Instructions` section. Identical
text in both arms → fairness preserved.

## Baseline launch (bash watchdog, 90-min cap)

```bash
cd results/<run-id>/repo
START=$(date +%s)
claude -p "$(cat /Users/sauhardgupta/internship/trying_fractal/fixtures/_directive.txt \
               /Users/sauhardgupta/internship/trying_fractal/fixtures/<task>/spec.md)" \
  --output-format json --dangerously-skip-permissions > ../claude.json 2>../claude.err &
PID=$!
( sleep 5400 && kill -TERM "$PID" 2>/dev/null ) &
WATCHER=$!
wait "$PID"; RC=$?
kill "$WATCHER" 2>/dev/null
echo "EXIT:$RC" >> ../claude.err
echo "WALL:$(($(date +%s)-START))" >> ../claude.err
```
EXIT 0 = completed (claude.json is valid). EXIT 143 = 90-min hard stop (claude.json partial/empty → record as "hard stop", score the repo as-is). Any other EXIT = crash (classify).

## Fractal launch (structural caps only — no --max-cost, poolside is unpriced)

```bash
cd results/<run-id>/repo
/Users/sauhardgupta/internship/trying_fractal/.venv/bin/fractal init --agent claude
/Users/sauhardgupta/internship/trying_fractal/.venv/bin/fractal commit "seed" --init
/Users/sauhardgupta/internship/trying_fractal/.venv/bin/fractal node init main \
  --provider openrouter --model poolside/laguna-s-2.1 \
  --max-iters N --max-depth N --max-children N --timeout T --agent claude
# author .worktrees/main/.fractal/main/NODE.md with directive + spec text
# (## Instructions = directive + spec; see "Autonomy directive" above), then:
/Users/sauhardgupta/internship/trying_fractal/.venv/bin/fractal node start main
```
Monitor via `fractal node status main` and `fractal node activity --json`. Do NOT steer (no interventions — log any). Extract BEFORE `fractal node delete`/`destroy`.

## Scoring (use anaconda base python — has pytest + setuptools, no network needed)

```bash
cd results/<run-id>/repo
# baseline + T1/T2: copy hidden acceptance suite
cp -R /Users/sauhardgupta/internship/trying_fractal/fixtures/<task>/acceptance .
pip install -e . --quiet 2>&1 | tail -1   # uses anaconda setuptools
python3 -m pytest acceptance/ -v          # T2: also pytest tests/ for regression
```
T3 cumulative: after D2, run `pytest acceptance/ tests/ -v` (D1+D2 acceptance + seed suite). After D3 fix, same must be green again.

## Extraction (run BEFORE any fractal node cleanup)

```bash
python3 tools/extract.py results/<run-id> --mode <baseline|fractal> \
  --repo results/<run-id>/repo --base seed --out results/<run-id>.json
```
Then rubric scores merge under the `scores` key in the same JSON (per rubric §3).

## Run-log discipline

Fill `runlog.md` immediately after each run. Interventions target = 0 (log every one). Crashes classified fractal-bug / agent-error / environment. If a fractal run ends non-green, record the pre-existing failure set (delta rule) before any bug planting.
