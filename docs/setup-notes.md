# Environment Setup + fractal 1.0.0 Capability Notes

Date: 2026-07-22. Machine: macOS (Darwin 25.3.0, arm64), Homebrew 5.1.14,
python3 = anaconda 3.13.5 (kept clean; fractal lives in a venv).

Consumers of this doc: **extractor author** — sections 3, 6, 7;
**run operator** — sections 2, 8, 9.

## 1. Installed components (verified)

| Component | Command | Verified output |
|---|---|---|
| tmux | `brew install tmux` | `tmux -V` -> `tmux 3.7b` |
| plasma-fractal | `python3 -m venv .venv && .venv/bin/pip install plasma-fractal==1.0.0` | `.venv/bin/fractal --version` -> `1.0.0` |
| plasma-wiki (dep) | installed with fractal | `plasma-wiki 1.1.0`; ships `.venv/bin/wiki` CLI |
| claude CLI | pre-existing at `~/.local/bin/claude` | `claude --version` -> `2.1.217 (Claude Code)` |

Note: `brew install tmux` initially failed because Homebrew's tap-trust check
refused to load the already-installed `mongodb/brew/mongodb-database-tools`
formula from an untrusted tap. Fixed with the targeted
`brew trust --formula mongodb/brew/mongodb-database-tools` (no whole-tap
trust). This was an environment quirk, not a fractal issue.

## 2. fractal 1.0.0 CLI surface

Top-level commands (`fractal --help`):

- `install` — install fractal + wiki skills for Claude Code / Codex
  (`--project`, `--link`). NOT required for node runs: each node worktree is
  seeded with its own skills (see section 6).
- `init [--agent <cmd>] [--provider <route>] [path]` — initialize a repo.
  Ran non-interactively as `fractal init --agent claude` (stdin `/dev/null`).
- `track` / `untrack` — toggle git-tracking of the user node's `.fractal/`
  (default = untracked via repo-local `.git/info/exclude`).
- `commit [msg] [--init] [--check] [--ignore-scope] [--force]` — commit an
  iteration's work; `--init` makes the baseline commit.
- `open [node]` — the TUI cockpit (`--light`/`--dark`).
- `pause` / `resume` — tree-wide pause/resume.
- `reset [--force]` — remove every node worktree, keep history.
- `destroy` — remove every node, branch, and the user node's data.
- `node` — node lifecycle (subcommands below).
- `radio` — inter-node messaging (send/post/reply/read/thread/sub/channel/...).
- `plan` — `plan init`, `plan list` (per-iteration plan files).

`fractal node` subcommands:
`init, start, finish, stop, pause, resume, kill, merge, delete, reconcile,
retire, unretire, attach, status, list, activity, approve, pending, chat,
update, time, config (get|set), cost (remaining|spent|breakdown)`.

There is NO top-level `run`/`launch` subcommand — a run is
`fractal node init <name> ...` (configure) then `fractal node start <ref>`
(launch in tmux). `--continue/--clean/--max-cost` on `start` relaunch a
stopped node.

**Node reference form:** `node init` takes the bare `<name>`; every other
`node` subcommand takes the DOTTED id `main.<name>` (verified live with
`start` / `status` / `activity` / `delete`).

### 2a. Cap / config flags (exact names, from `fractal node init --help`)

| Knob | Flag | Type / notes |
|---|---|---|
| Per-run iteration cap | `--max-iters <int>` | default unlimited |
| Max child nesting depth | `--max-depth <int>` | default unlimited |
| Max direct children | `--max-children <int>` | default unlimited |
| Max total descendants | `--max-descendants <int>` | default unlimited |
| Cost cap per run (USD) | `--max-cost <float>` | runs are isolated; each launch re-arms; a budget-ended run refuses bare `--continue` without an explicit `--max-cost` |
| Cost cap per iteration (USD) | `--max-iter-cost <float>` | |
| Cost cap per step (USD) | `--max-step-cost <float>` | warn-only when unenforceable |
| Cleanup reserve | `--reserve-budget <str>` | USD or N% of `--max-cost` (default 10%; observed auto-computed 0.15 on `--max-cost 1.50`) |
| Whole-run time budget | `--timeout <str>` | e.g. 30s, 10m, 1.5h |
| Per-iteration time budget | `--iter-timeout <str>` | |
| Per-step time budget | `--step-timeout <str>` | |
| Step retries | `--step-retries <int>` | default 1; 0 disables |
| Retry backoff | `--step-retry-backoff <str>` | default 10s |
| Iteration schedule | `--interval <str>` | fixed schedule |
| Inter-iteration delay | `--sleep <str>` | |
| Approval-wait poll | `--wait <str>` | default 1m |
| Backend (agent CLI) | `--agent <str>` | claude, codex, grok, opencode, omp; inherited from nearest ancestor |
| Provider route | `--provider <str>` | e.g. openrouter; default = vendor-native endpoint |
| Model override | `--model <str>` | passed to agent CLI via `--model` |
| Reasoning effort | `--effort <str>` | passed to agent CLI |
| Branch base | `--base <str>` | also squash-merge target |
| Subdirectory scope | `--scope <str>` | comma-separated, repeatable |
| Meta-config branch | `--meta <str>` | |
| Seed from parent | `--inherit <str>` | steps, scripts, skills, config, or all |
| Sync mode | `--sync / --no-sync` | default enabled |
| Detached steps | `--detached / --no-detached` | default continuous |
| Push to remote | `--local / --no-local` | `--local` skips pushing |
| No subscriptions | `--blind` | |
| Reinitialize | `--reset` | |

### 2b. Config-file mechanism

- Per-node config lives in `<node_dir>/config.json` (see section 6 for paths).
  `fractal init` (repo) writes the user node's `.fractal/main/config.json`;
  `fractal node init` writes the node's own `config.json` with every cap as a
  key (`max_iters`, `max_depth`, `max_children`, `max_descendants`,
  `max_cost`, `max_iter_cost`, `max_step_cost`, `reserve_budget`, `timeout`,
  `iter_timeout`, `step_timeout`, `agent`, `provider`, `model`, `effort`,
  `sync`, `detached`, `local`, `blind`, `scope`, `base`, ...).
  Retry/schedule knobs (`--step-retries`, `--step-retry-backoff`,
  `--interval`, `--sleep`, `--wait`) are accepted at init; their individual
  config.json persistence was not separately verified (probe node configs
  were removed during cleanup).
- `fractal node start` reads run parameters FROM `config.json`; only
  `--continue`, `--clean`, `--max-cost` are set at launch.
- Post-init edits: `fractal node config get|set <node> key=value ...`
  (confirms old -> new), or edit the JSON before launch.
- Verified example: `fractal node init probe_child --max-iters 2 --max-depth 1
  --max-children 2 --max-cost 1.50 --agent claude` wrote exactly those values
  into the node config (`"max_cost": 1.5, "reserve_budget": 0.15`).

## 3. Headless baseline smoke test (claude -p)

Command (in a scratch git repo with `hello.py` committed):

```
claude -p "Add a docstring to hello.py and commit" \
  --output-format json --dangerously-skip-permissions > /tmp/probe-baseline.json
```

Exit 0; claude actually edited `hello.py` and committed (`cbe6ba9 Add
docstring to hello.py`). The JSON result object contains ALL of:

- `total_cost_usd` (float; probe: 0.167949) — USD cost IS present
- `duration_ms` (67532), `duration_api_ms` (47271), `ttft_ms`
- `num_turns` (4), `stop_reason`, `session_id`, `result` (text), `is_error`,
  `subtype` ("success"), `terminal_reason`
- `usage`: `input_tokens` (21404), `output_tokens` (553),
  `cache_read_input_tokens` (94208), `cache_creation_input_tokens`,
  `service_tier`, nested `cache_creation` buckets
- `modelUsage.<slug>.*`: per-model `inputTokens`/`outputTokens`/
  `cacheReadInputTokens`/`costUSD`/`contextWindow`; slug observed:
  `moonshotai/kimi-k3[1m]` (env pins the bare slug `moonshotai/kimi-k3`;
  the `[1m]` suffix is the 1M-context variant, consistent with
  `CLAUDE_CODE_MAX_CONTEXT_TOKENS=1048576`)

=> The evaluation's efficiency metric can be tokens + USD + wall time.
All three are available per headless invocation.

## 4. Model / config identity (secrets redacted)

- claude CLI 2.1.217, routed through a gateway: `ANTHROPIC_BASE_URL=https://openrouter.ai/api`
- All model slots pinned via env: `ANTHROPIC_DEFAULT_SONNET_MODEL`,
  `ANTHROPIC_DEFAULT_OPUS_MODEL`, `ANTHROPIC_DEFAULT_HAIKU_MODEL`,
  `CLAUDE_CODE_SUBAGENT_MODEL` — all `moonshotai/kimi-k3`
- `CLAUDE_CODE_MAX_CONTEXT_TOKENS=1048576`, `CLAUDE_EFFORT=medium`
  (`effortLevel: medium` in `~/.claude/settings.json`; no `model` key there)
- Auth via `ANTHROPIC_AUTH_TOKEN` / `ANTHROPIC_API_KEY` (present, REDACTED)
- `~/.claude/settings.json` carries no model override — model identity is
  fully env-driven. (Security aside: that file also stores MCP server tokens
  in plaintext, e.g. a GitHub MCP bearer token — not reproduced here.)

## 5. Wiki persistence verdict (LOAD-BEARING for T3)

**VERDICT: the wiki PERSISTS across invocations and across fractal sessions.**

- `WIKI_DIR` = `<repo>/wiki/` at the repo root (for a sub-project:
  `<repo>/<project>/wiki/`). In the probe: `/tmp/fractal-probe/wiki/`.
- The `.wiki/` tool directory INSIDE the wiki (`wiki/.wiki/settings.json`) is
  the declared-root marker; `wiki/_index.md` is the root index. The `wiki`
  CLI resolves its root by walking up to that marker (else `{cwd}/wiki/`).
- Lifecycle: created by `fractal init` (via `ensure_project_wiki`), then it's
  plain git-tracked content. `fractal commit --init` (baseline) commits
  `wiki/` (incl. `.wiki/settings.json`; `.wiki/cache/` is self-ignored).
  `.gitattributes` registers a custom merge driver `**/_index.md merge=wiki`
  with `git config merge.wiki.driver = "wiki _merge %O %A %B %L %P"` (set
  repo-locally by init) — concurrent index edits across branches auto-merge.
- Because the wiki is committed content, every node worktree checks it out:
  verified `.worktrees/main.probe_child/wiki/probe_persistence.md` existed in
  the child node's worktree immediately after `node init`.
- Persistence test performed: created `wiki/probe_persistence.md` +
  `wiki update` (one process), then `wiki read probe_persistence` and
  `wiki map` in SEPARATE processes (different cwd, explicit `--path`) — page
  fully visible, frontmatter intact. Page also survived the whole subsequent
  fractal lifecycle (baseline commit, two node init/delete cycles) and is
  still on disk.
- Page creation flow (per bundled wiki skill): write a markdown file into the
  wiki tree, then `wiki update` stitches indexes/frontmatter. NOTE: fractal
  seeds the wiki with the strict ASCII-IDENTIFIER naming policy —
  `probe-persistence.md` (dash) is rejected by lint/update; use
  `probe_persistence.md` (underscore). Fixtures must name wiki pages
  accordingly.
- T3 implication: multi-session memory via the wiki works — a later session
  (same repo, or a node worktree on a branch that carries the commits) sees
  earlier sessions' pages. Wiki state travels via git commits, so whether a
  session sees another's page depends on branch/merge topology, not on any
  fractal process staying alive.

## 6. On-disk layout (verified in /tmp/fractal-probe)

```
<repo>/
  .fractal/main/            # user node data dir (git-excluded by default)
    config.json             # {"user": true, "project": ".", "root": "main", "agent": "claude"}
    .db (+ .db-shm/.db-wal) # CENTRAL SQLite DB (WAL mode) — the only DB; nodes share it
  .worktrees/
    .project/main/          # immutable project-layout cache
    <node_branch>/          # PER-NODE WORKTREE, e.g. .worktrees/main.probe_child/
      .fractal/<node_branch>/
        config.json         # all caps/settings (section 2b)
        NODE.md             # task contract (Instructions + Completion Requirements)
        .status             # lifecycle status file (idle|active|paused|...)
        memory/ plans/ scripts/ tmp/
        .claude/settings.json  # seeded: {"model": "best", "effortLevel": "high",
                               #   permissions.defaultMode: "bypassPermissions", ...}
        skills/             # fractal, wiki, radio, memory SKILL.md copies
        steps/              # 00-PREPARE.md 01-PLAN.md 02-EXECUTE.md 03-REVIEW.md 04-COMMIT.md
      wiki/                 # checkout of the project wiki (git content)
  wiki/                     # project wiki at repo root (section 5)
  .gitattributes            # registers the wiki merge driver
```

- Node branch naming: `<parent>.<child>` dotted (user node = `main`, child =
  `main.probe_child`). Worktree path = `<repo>/.worktrees/<dotted branch>/`.
- `fractal node delete <node> --force` removes worktree + branch cleanly
  (verified twice).

## 7. SQLite schema (for the extractor, T6)

DB path: `<repo>/.fractal/main/.db` (root/user node's data dir; WAL mode —
copy `.db`, `.db-wal`, `.db-shm` together or read via sqlite3 which handles
WAL). Tables (from `fractal/core/schema.sql`, verified live with `.tables`):

- `nodes(node_id, node UNIQUE, title, status, max_cost, max_depth,
  max_children, max_descendants, created_at)` — caps recorded here
  (verified: `main.probe_child|Probe Child|idle|1.5|1|2`).
- `runs(run_id, node, parent_run_id, agent, max_cost, status, exit_code,
  metadata, started_at, ended_at)`
- `iters(iter_id, node, run_id FK, iter, agent, model, session, status,
  exit_code, metadata, started_at, ended_at)`
- `steps(step_id, node, iter_id FK, run_id FK, step, step_name, agent, model,
  session, status, exit_code, cost REAL, approved, metadata, started_at,
  ended_at)` — per-step USD cost lands here.
- `events(event_id, node, step_id, iter_id, run_id, event, actor, status,
  exit_code, metadata, created_at)` — lifecycle events; kinds: init, spawn,
  commit, approve, merge, delete, orphan, start, finish, finish_cancel, stop,
  kill, pause, resume, retire, unretire (verified rows: `init`/`spawn`).
- `signals`, `messages`/`archive`/`channels`/`subs`/`reacts`/`reads` (radio).
- VIEW `activity(timestamp, node, event_id, step_id, iter_id, run_id, event,
  actor, status, exit_code, metadata, duration, cost)` — unions run/iter/step
  start+end rows and node events; end rows carry computed `duration` (s) and
  summed `cost`. This is the cheapest extractor source.
- Indexes: messages(parent), messages(node,channel), runs(node),
  runs(parent), steps(run), steps(iter).

CLI alternatives to raw SQL: `fractal node activity --json`,
`fractal node cost spent|breakdown|remaining`, `fractal node list --csv`,
`fractal node time remaining`.

## 8. Cost-tracking + model-routing caveats (IMPORTANT for run design)

- fractal's claude backend invokes `claude -p --output-format stream-json
  --include-partial-messages ...`. With the DEFAULT provider (vendor-native),
  the result frame's `total_cost_usd` is recorded as authoritative.
- With `--provider openrouter`, fractal instead RE-PRICES the result usage
  through the LiteLLM table (`~/.fractal/pricing.json` cache), because the
  gateway's wire cost is considered unreliable for unknown slugs.
- Checked the LiteLLM table (2026-07-22): **no `moonshotai/kimi-k3` entry**
  (79 kimi/moonshot keys exist — k2.5/k2.6/K2-Thinking etc. — none for k3).

### Verified probe runs (real `node start` executions, /tmp/fractal-probe)

| Run | Config | `iters.model` | Outcome |
|---|---|---|---|
| A | default provider, no `--model` | `best` | FAILED at agent boundary — the native-provider path strips the env routing and hits the vendor endpoint without valid OAuth (auth error) |
| B | `--provider openrouter --model moonshotai/kimi-k3 --max-cost 0.50` | `moonshotai/kimi-k3` | REFUSED pre-launch: "cost cap set but model 'moonshotai/kimi-k3' has no pricing entry; set a priced model or remove the cost cap" — hard gate, NOT warn-only |
| C | `--provider openrouter --model moonshotai/kimi-k3`, no cost cap | `moonshotai/kimi-k3` | FAILED: "agent error (exit 1); unpriced" — root cause confirmed by Run D: the OpenRouter account had hit 402 credit exhaustion at that moment |
| D | `--provider openrouter --model moonshotai/kimi-k3 --max-iters 1 --step-retries 0`, no cost cap, account topped up | `moonshotai/kimi-k3` | **COMPLETED** (~400s, trivial task done, `probe.txt` written). All steps `completed`; `steps.cost` EMPTY (unpriced); `iters.session` recorded (`033ce048-...`) |

### Consequences for run design (FINAL — user switched to poolside, 2026-07-23)

- Model switched to `poolside/laguna-s-2.1` for BOTH arms (user decision, 2026-07-23).
  kimi-k3 was abandoned on cost grounds ($3/$15 per M tokens; full eval ≈ $45;
  user had $9). poolside is $0.10/$0.20/M — full eval ≈ $2-3.
- `poolside/laguna-s-2.1` is NOT in the LiteLLM table either (2026-07-23 check),
  so `--max-cost` is still hard-refused for it. Bounding stays STRUCTURAL only:
  `--max-iters`, `--max-depth`, `--max-children`, `--max-descendants`,
  `--timeout`, `--iter-timeout`, `--step-timeout`. fractal warns at start:
  "spend is untracked and bounded only by --max-iters/--timeout" — accepted.
- Spend/tokens per fractal run are rehydrated from
  `~/.claude/projects/*/<session>.jsonl` using `iters.session` /
  `steps.session` (both recorded per step). The extractor (T6) must do this.
- FAIRNESS: both arms run kimi-k3 — baseline via env-pinned `claude -p`
  (wire `total_cost_usd` present), fractal via explicit `--model`. Same
  model, same gateway. Methodology discloses `moonshotai/kimi-k3[1m]`.
- PRE-FLIGHT CHECK for run day: after the first iteration of the first real
  fractal run, inspect `iters.model` + confirm the session JSONL exists.
- Token counts are backend-independent ground truth; USD figures are
  gateway-computed estimates. Report both.

### Verified probe runs on poolside (2026-07-23)

| Probe | Config | `iters.model` | Outcome |
|---|---|---|---|
| baseline | `claude -p` (env poolside) | `poolside/laguna-s-2.1[1m]` | completed; `total_cost_usd` 0.332297; `duration_ms` 24731; usage present; commit made |
| fractal node | `--provider openrouter --model poolside/laguna-s-2.1 --max-iters 1 --step-retries 0 --agent claude` (no cost cap) | `poolside/laguna-s-2.1` | completed (~170s, faster than kimi); `probe.txt` = "done"; all 5 pipeline steps completed (SYNC/PREPARE/PLAN/EXECUTE/REVIEW/COMMIT); `iters.session` recorded (`b5acf04c-...`) for rehydration |

- Env is now native poolside in the running session:
  `ANTHROPIC_DEFAULT_SONNET_MODEL=poolside/laguna-s-2.1`. No context-window
  change needed — poolside's 1M ctx matches `CLAUDE_CODE_MAX_CONTEXT_TOKENS=1048576`.
- Observed wire slug `poolside/laguna-s-2.1[1m]` (the `[1m]` = 1M-context variant).

## 9. Reproduction cheat-sheet

```bash
brew install tmux                                    # 3.7b
python3 -m venv .venv && .venv/bin/pip install plasma-fractal==1.0.0
.venv/bin/fractal --version                          # 1.0.0

mkdir -p /tmp/fractal-probe && cd /tmp/fractal-probe
git init -q && git commit -q --allow-empty -m init
~/internship/trying_fractal/.venv/bin/fractal init --agent claude   # non-interactive
~/internship/trying_fractal/.venv/bin/fractal commit "baseline" --init
~/internship/trying_fractal/.venv/bin/fractal node init <name> \
    --provider openrouter --model poolside/laguna-s-2.1 \
    --max-iters N --max-depth N --max-children N --timeout T --agent claude
# NO --max-cost (poolside unpriced in LiteLLM) — bound by iters/time, section 8
# author .worktrees/main.<name>/.fractal/main.<name>/NODE.md, then:
~/internship/trying_fractal/.venv/bin/fractal node start main.<name>
```
