#!/usr/bin/env python3
"""Run-metrics extractor for the fractal-vs-baseline evaluation (Task 6).

Usage:
    python3 tools/extract.py <run-dir> --mode fractal|baseline \
        --out results/<id>.json [--base REF] [--repo PATH]
        [--claude-json PATH] [--claude-projects DIR]

Run-dir layout (see docs/plans + docs/setup-notes.md):
    <run-dir>/repo/                 working repo of the run (default --repo)
    <run-dir>/claude.json           baseline arm: `claude -p --output-format
                                    json` result object (default --claude-json)
    <repo>/.fractal/main/.db        fractal arm: central SQLite DB (WAL mode)
    <repo>/.worktrees/<branch>/     fractal arm: per-node worktrees
    <repo>/wiki/                    project wiki (fractal arm snapshot)

Fractal-arm tokens/cost do NOT come from the DB (kimi-k3 is unpriced, so
`steps.cost` stays empty). They are rehydrated from the claude session
transcripts at ~/.claude/projects/<cwd-slug>/<session-id>.jsonl using the
session ids recorded in `iters.session` / `steps.session`. Assistant events
carry `message.usage` with input_tokens / output_tokens /
cache_read_input_tokens / cache_creation_input_tokens; the same message id
may appear on multiple lines as streaming progresses, so events are deduped
by message id KEEPING THE LAST (most complete) usage record. Verified against
the real run-D probe transcript (setup-notes section 8): 72 assistant events
/ 34 distinct message ids, last-wins == max-wins on every duplicated id; a
naive per-line sum would overcount ~2.4x.

OUTPUT JSON SCHEMA (stable — rubric scores later merge under a "scores" key):
{
  "run_id":            str,   // basename of the run dir
  "mode":              "fractal" | "baseline",
  "extracted_at":      str,   // ISO-8601 UTC, e.g. 2026-07-22T12:34:56Z
  "extractor_version": str,
  "wall_clock_s":      float | null,  // fractal: DB min(start)->max(end);
                                      // baseline: claude.json duration_ms/1000
  "tokens":            {input_tokens, output_tokens, cache_read_input_tokens,
                        cache_creation_input_tokens} | null,
  "cost_usd":          float | null,  // baseline: wire total_cost_usd;
                                      // fractal: null (unpriced model —
                                      // tokens are the ground truth)
  "git": {
    "base":      str,                 // ref used for ..HEAD ranges
    "repo":      GIT_STATS,           // top-level repo
    "worktrees": {branch: GIT_STATS}  // fractal only ({} in baseline)
  },
  "tree": {                           // fractal only (null in baseline)
    "db": {
      "path": str,
      "row_counts": {nodes, runs, iters, steps, events, signals, messages},
      "steps_cost_total": float, "steps_with_cost": int,
      "nodes": [row...], "runs": [row...], "iters": [row...],
      "steps": [row...], "events": [row...]      // full rows incl. timestamps
    },
    "metrics": {
      "node_count": int, "max_depth": int,   // max dots in dotted node names
      "total_iters": int, "per_node_iters": {node: int},
      "spawn_events": int, "node_statuses": {node: status},
      "models_seen": [str]                    // sanity: all poolside/laguna-s-2.1
    }
  } | null,
  "wiki": {                           // fractal only (null in baseline)
    "wiki_present": bool, "page_count": int, "total_bytes": int,
    "pages": [{"path": rel, "bytes": int}]    // .wiki/ tool dir excluded
  } | null,
  "sessions": [                       // fractal: one per DB session id;
                                      // baseline: one from claude.json.
                                      // Same keys in both modes; baseline
                                      // fills transcript-only fields w/ null.
     {"session_id": str, "source": "transcript" | "claude.json",
      "found": bool, "transcript": str | null,
      "tokens": {...} | null, "models_seen": [str],
      "assistant_messages": int | null, "duplicate_events": int | null}
  ],
  "baseline": {                       // baseline only (null in fractal)
     "api_time_s": float | null,      // duration_api_ms/1000 (vs wall_clock_s)
     "num_turns": int, "is_error": bool, "subtype": str, "stop_reason": str,
     "model_usage": {...}, "models_seen": [str]
  } | null,
  "notes": [str]
}
where GIT_STATS = {"base", "head", "commit_count", "commits": [oneline...],
                   "files_changed", "insertions", "deletions", "shortstat"}.
A stale/partial worktree entry is {"error": str} (no GIT_STATS keys).

Exit codes: 0 ok; 2 missing expected artifact (fractal DB, claude.json, or
repo). A missing wiki dir is NOT an error — it yields wiki.present=false.
"""

import argparse
import json
import re
import sqlite3
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

EXTRACTOR_VERSION = "1.0"

TOKEN_KEYS = (
    "input_tokens",
    "output_tokens",
    "cache_read_input_tokens",
    "cache_creation_input_tokens",
)

# Tables dumped as row counts only for signals/messages (YAGNI deep-dive),
# full rows for the tree-relevant tables (they are tiny: dozens of rows).
COUNT_TABLES = ("nodes", "runs", "iters", "steps", "events", "signals",
                "messages")
FULL_TABLES = ("nodes", "runs", "iters", "steps", "events")


class ExtractError(Exception):
    """Missing/unreadable expected artifact; reported as exit code 2."""


# --------------------------------------------------------------------------
# git helpers
# --------------------------------------------------------------------------

def _run_git(repo, *args):
    try:
        proc = subprocess.run(
            ["git", "-C", str(repo), *args],
            capture_output=True, text=True, timeout=60,
        )
    except subprocess.TimeoutExpired:
        raise RuntimeError(f"git {' '.join(args)} timed out in {repo}")
    if proc.returncode != 0:
        raise RuntimeError(
            f"git {' '.join(args)} failed in {repo}: {proc.stderr.strip()}")
    return proc.stdout


def _root_commit(repo):
    """First root commit of HEAD (baseline mode default base)."""
    out = _run_git(repo, "rev-list", "--max-parents=0", "HEAD")
    roots = out.split()
    if not roots:
        raise RuntimeError(f"no commits in {repo}")
    return roots[0]


def git_stats(repo, base):
    """Commit list + diffstat of `base..HEAD` in `repo`.

    Returns {"base", "head", "commit_count", "commits", "files_changed",
    "insertions", "deletions", "shortstat"}. An empty range yields zeros.
    Raises RuntimeError on a bad base or non-repo path.
    """
    try:
        head = _run_git(repo, "rev-parse", "HEAD").strip()
        count = int(_run_git(repo, "rev-list", "--count",
                             f"{base}..HEAD").strip())
        log = _run_git(repo, "log", "--oneline", f"{base}..HEAD")
        shortstat = _run_git(repo, "diff", "--shortstat",
                             f"{base}..HEAD").strip()
    except RuntimeError as exc:
        raise RuntimeError(
            f"git stats failed for {repo} vs base {base!r}: {exc}") from exc

    def _num(pattern):
        m = re.search(pattern, shortstat)
        return int(m.group(1)) if m else 0

    return {
        "base": base,
        "head": head,
        "commit_count": count,
        "commits": [ln for ln in log.splitlines() if ln.strip()],
        "files_changed": _num(r"(\d+) files? changed"),
        "insertions": _num(r"(\d+) insertions?\(\+\)"),
        "deletions": _num(r"(\d+) deletions?\(-\)"),
        "shortstat": shortstat,
    }


# --------------------------------------------------------------------------
# baseline: claude -p JSON
# --------------------------------------------------------------------------

def parse_baseline_json(path):
    """Parse a `claude -p --output-format json` result object.

    Normalizes usage tokens (missing keys -> 0), cost, durations
    (duration_ms -> wall_clock_s; duration_api_ms -> api_time_s) and the
    per-model modelUsage block.
    """
    try:
        data = json.loads(Path(path).read_text())
    except (json.JSONDecodeError, OSError) as exc:
        raise ExtractError(f"cannot parse claude.json {path}: {exc}") from exc
    usage = data.get("usage") or {}
    tokens = {k: int(usage.get(k) or 0) for k in TOKEN_KEYS}
    model_usage = data.get("modelUsage") or {}

    def _ms(key):
        val = data.get(key)
        return val / 1000.0 if isinstance(val, (int, float)) else None

    return {
        "cost_usd": data.get("total_cost_usd"),
        "wall_clock_s": _ms("duration_ms"),
        "api_time_s": _ms("duration_api_ms"),
        "num_turns": data.get("num_turns"),
        "session_id": data.get("session_id"),
        "is_error": data.get("is_error"),
        "subtype": data.get("subtype"),
        "stop_reason": data.get("stop_reason"),
        "tokens": tokens,
        "model_usage": model_usage,
        "models_seen": sorted(model_usage.keys()),
    }


# --------------------------------------------------------------------------
# fractal: SQLite DB
# --------------------------------------------------------------------------

def sqlite_dump(db_path):
    """Dump the fractal DB: row counts for all known tables, full rows for
    nodes/runs/iters/steps/events, and the steps cost aggregates.

    The DB is WAL-mode; sqlite3 handles WAL natively and readers do not
    block writers (verified: rows committed by a still-open writer are
    visible through the -wal file). We open read-only via a
    `file:...?mode=ro` URI so the run's artifacts are never mutated. If the
    read-only open fails (older/stricter SQLite builds cannot always open a
    WAL database ro when the -shm sidecar is missing), we fall back to a
    normal connection, which recovers the shm/wal state. Any sqlite failure
    becomes ExtractError so the CLI exits 2 with a clear message.
    """
    db_path = Path(db_path)
    if not db_path.exists():
        raise ExtractError(f"fractal DB not found: {db_path}")

    def _force_open(conn):
        # connect is lazy AND "SELECT 1" need not touch the file — read the
        # schema instead so open/recovery failures surface here, inside the
        # fallback/error handling below.
        conn.execute("SELECT name FROM sqlite_master LIMIT 1").fetchone()
        return conn

    conn = None
    try:
        try:
            conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
            _force_open(conn)
        except sqlite3.OperationalError:
            if conn is not None:
                conn.close()
            conn = sqlite3.connect(str(db_path))
            _force_open(conn)
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        row_counts = {
            t: cur.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
            for t in COUNT_TABLES
        }
        dump = {
            "path": str(db_path),
            "row_counts": row_counts,
        }
        for t in FULL_TABLES:
            pk = f"{t[:-1]}_id"  # nodes->node_id, iters->iter_id, ...
            dump[t] = [dict(r) for r in
                       cur.execute(f"SELECT * FROM {t} ORDER BY {pk}")]
        cost_sum, cost_n = cur.execute(
            "SELECT COALESCE(SUM(cost), 0), COUNT(cost) FROM steps"
        ).fetchone()
        dump["steps_cost_total"] = cost_sum
        dump["steps_with_cost"] = cost_n
        return dump
    except sqlite3.Error as exc:
        raise ExtractError(
            f"cannot read fractal DB {db_path}: {exc}") from exc
    finally:
        if conn is not None:
            conn.close()


def tree_metrics(dump):
    """Tree-shape metrics from a sqlite_dump: node count, max depth (dots in
    dotted branch names), per-node iter counts, spawn events, node statuses,
    and the models observed across iters/steps."""
    nodes = dump["nodes"]
    iters = dump["iters"]
    per_node_iters = {}
    for it in iters:
        per_node_iters[it["node"]] = per_node_iters.get(it["node"], 0) + 1
    models = {r["model"] for r in iters + dump["steps"] if r.get("model")}
    return {
        "node_count": len(nodes),
        "max_depth": max((n["node"].count(".") for n in nodes), default=0),
        "total_iters": len(iters),
        "per_node_iters": per_node_iters,
        "spawn_events": sum(1 for e in dump["events"]
                            if e["event"] == "spawn"),
        "node_statuses": {n["node"]: n["status"] for n in nodes},
        "models_seen": sorted(models),
    }


def _parse_ts(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def wall_clock_from_dump(dump):
    """Wall-clock seconds: min started_at -> max ended_at across runs
    (falling back to iters). None when no usable timestamps exist."""
    for table in ("runs", "iters"):
        starts = [_parse_ts(r["started_at"]) for r in dump[table]
                  if r.get("started_at")]
        ends = [_parse_ts(r["ended_at"]) for r in dump[table]
                if r.get("ended_at")]
        if starts and ends:
            return (max(ends) - min(starts)).total_seconds()
    return None


# --------------------------------------------------------------------------
# fractal: session transcript rehydration
# --------------------------------------------------------------------------

def parse_session_jsonl(path):
    """Sum usage across a claude session transcript.

    Each line is a JSON event; assistant events carry message.usage with the
    four token counters. The same message id may appear on multiple lines as
    streaming progresses (verified on a real kimi-k3 probe transcript: 72
    assistant events / 34 distinct ids), so events are deduped by message id
    keeping the LAST record per id (the most complete one).
    """
    by_msg = {}  # message id -> (tokens dict, model); last write wins
    usage_events = 0
    skipped_lines = 0
    for line in Path(path).read_text().splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            skipped_lines += 1
            continue
        if ev.get("type") != "assistant":
            continue
        msg = ev.get("message") or {}
        usage = msg.get("usage")
        if not isinstance(usage, dict):
            continue
        mid = msg.get("id")
        if mid is None:
            mid = f"__no_id_{usage_events}"  # cannot dedupe; count each
        usage_events += 1
        by_msg[mid] = (
            {k: int(usage.get(k) or 0) for k in TOKEN_KEYS},
            msg.get("model"),
        )
    tokens = {k: sum(u[k] for u, _ in by_msg.values()) for k in TOKEN_KEYS}
    return {
        "tokens": tokens,
        "assistant_messages": len(by_msg),
        "usage_events": usage_events,
        "duplicate_events": usage_events - len(by_msg),
        "models_seen": sorted({m for _, m in by_msg.values() if m}),
        "skipped_lines": skipped_lines,
    }


def find_session_transcript(projects_root, session_id):
    """Locate ~/.claude/projects/<cwd-slug>/<session-id>.jsonl."""
    root = Path(projects_root)
    if not root.is_dir():
        return None
    matches = sorted(root.glob(f"*/{session_id}.jsonl"))
    return matches[0] if matches else None


# --------------------------------------------------------------------------
# wiki snapshot
# --------------------------------------------------------------------------

def wiki_snapshot(wiki_dir):
    """List wiki pages (relative paths + byte sizes). The `.wiki/` tool
    directory inside the wiki is excluded. A missing dir is not an error."""
    wiki_dir = Path(wiki_dir)
    if not wiki_dir.is_dir():
        return {"wiki_present": False, "page_count": 0, "total_bytes": 0,
                "pages": []}
    pages = []
    for page in sorted(wiki_dir.rglob("*.md")):
        rel = page.relative_to(wiki_dir)
        if ".wiki" in rel.parts:
            continue
        pages.append({"path": str(rel), "bytes": page.stat().st_size})
    return {
        "wiki_present": True,
        "page_count": len(pages),
        "total_bytes": sum(p["bytes"] for p in pages),
        "pages": pages,
    }


# --------------------------------------------------------------------------
# per-mode extraction
# --------------------------------------------------------------------------

def extract_fractal(repo, base, projects_root):
    repo = Path(repo)
    if not repo.is_dir():
        raise ExtractError(f"repo not found: {repo}")
    dump = sqlite_dump(repo / ".fractal" / "main" / ".db")

    sessions = []
    token_total = {k: 0 for k in TOKEN_KEYS}
    found_any = False
    session_ids = sorted({r["session"] for r in dump["iters"] + dump["steps"]
                          if r.get("session")})
    for sid in session_ids:
        entry = {"session_id": sid, "source": "transcript"}
        transcript = find_session_transcript(projects_root, sid)
        if transcript is None:
            entry.update(found=False, transcript=None, tokens=None,
                         models_seen=[], assistant_messages=None,
                         duplicate_events=None)
        else:
            parsed = parse_session_jsonl(transcript)
            entry.update(
                found=True, transcript=str(transcript),
                tokens=parsed["tokens"], models_seen=parsed["models_seen"],
                assistant_messages=parsed["assistant_messages"],
                duplicate_events=parsed["duplicate_events"],
            )
            for k in TOKEN_KEYS:
                token_total[k] += parsed["tokens"][k]
            found_any = True
        sessions.append(entry)

    try:
        repo_stats = git_stats(repo, base)
    except RuntimeError as exc:
        raise ExtractError(str(exc)) from exc
    worktrees = {}
    wt_root = repo / ".worktrees"
    if wt_root.is_dir():
        for wt in sorted(p for p in wt_root.iterdir()
                         if p.is_dir() and p.name != ".project"):
            try:
                worktrees[wt.name] = git_stats(wt, base)
            except RuntimeError as exc:  # stale/partial worktree: record, not fatal
                worktrees[wt.name] = {"error": str(exc)}

    notes = [
        "cost_usd is null: poolside/laguna-s-2.1 has no pricing entry, so "
        "fractal steps.cost is empty; rehydrated token counts are the "
        "ground-truth efficiency metric (setup-notes section 8).",
    ]
    missing = [s["session_id"] for s in sessions if not s["found"]]
    if missing:
        notes.append(f"transcripts not found for sessions: {missing}")
    if not session_ids:
        notes.append("no session ids recorded in iters/steps")

    return {
        "mode": "fractal",
        "wall_clock_s": wall_clock_from_dump(dump),
        "tokens": token_total if found_any else None,
        "cost_usd": None,
        "git": {"base": base, "repo": repo_stats, "worktrees": worktrees},
        "tree": {"db": dump, "metrics": tree_metrics(dump)},
        "wiki": wiki_snapshot(repo / "wiki"),
        "sessions": sessions,
        "baseline": None,
        "notes": notes,
    }


def extract_baseline(repo, base, claude_json):
    repo = Path(repo)
    if not repo.is_dir():
        raise ExtractError(f"repo not found: {repo}")
    claude_json = Path(claude_json)
    if not claude_json.is_file():
        raise ExtractError(f"claude.json not found: {claude_json}")
    parsed = parse_baseline_json(claude_json)

    resolved_base = base
    if resolved_base is None:
        try:
            resolved_base = _root_commit(repo)
        except RuntimeError as exc:
            raise ExtractError(str(exc)) from exc
    try:
        repo_stats = git_stats(repo, resolved_base)
    except RuntimeError as exc:
        raise ExtractError(str(exc)) from exc

    sessions = []
    if parsed["session_id"]:
        sessions.append({
            "session_id": parsed["session_id"],
            "source": "claude.json",
            "found": True,
            "transcript": None,  # tokens come from the wire result object
            "tokens": parsed["tokens"],
            "models_seen": parsed["models_seen"],
            "assistant_messages": None,
            "duplicate_events": None,
        })
    return {
        "mode": "baseline",
        "wall_clock_s": parsed["wall_clock_s"],
        "tokens": parsed["tokens"],
        "cost_usd": parsed["cost_usd"],
        "git": {"base": resolved_base, "repo": repo_stats, "worktrees": {}},
        "tree": None,
        "wiki": None,
        "sessions": sessions,
        "baseline": {
            "api_time_s": parsed["api_time_s"],
            "num_turns": parsed["num_turns"],
            "is_error": parsed["is_error"],
            "subtype": parsed["subtype"],
            "stop_reason": parsed["stop_reason"],
            "model_usage": parsed["model_usage"],
            "models_seen": parsed["models_seen"],
        },
        "notes": [
            "wall_clock_s is claude.json duration_ms (total wall, incl. "
            "non-API overhead); baseline.api_time_s is duration_api_ms.",
        ],
    }


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Extract per-run metrics into results/<id>.json "
                    "(see module docstring for the output schema).")
    parser.add_argument("run_dir", help="run directory, e.g. results/t1-base")
    parser.add_argument("--mode", required=True,
                        choices=("fractal", "baseline"))
    parser.add_argument("--base", default=None,
                        help="git ref for <base>..HEAD ranges (default: "
                             "'main' in fractal mode; the repo root commit "
                             "in baseline mode)")
    parser.add_argument("--repo", default=None,
                        help="working repo path (default <run-dir>/repo)")
    parser.add_argument("--out", required=True, help="output JSON path")
    parser.add_argument("--claude-json", default=None,
                        help="baseline result JSON (default "
                             "<run-dir>/claude.json)")
    parser.add_argument("--claude-projects", default=None,
                        help="claude session transcript root (default "
                             "~/.claude/projects)")
    args = parser.parse_args(argv)

    run_dir = Path(args.run_dir)
    repo = Path(args.repo) if args.repo else run_dir / "repo"
    projects_root = (Path(args.claude_projects).expanduser()
                     if args.claude_projects
                     else Path.home() / ".claude" / "projects")

    try:
        if args.mode == "fractal":
            base = args.base or "main"
            result = extract_fractal(repo, base, projects_root)
        else:
            claude_json = (Path(args.claude_json) if args.claude_json
                           else run_dir / "claude.json")
            result = extract_baseline(repo, args.base, claude_json)
    except ExtractError as exc:
        print(f"extract: error: {exc}", file=sys.stderr)
        return 2

    payload = {
        "run_id": run_dir.resolve().name,
        "extracted_at": datetime.now(timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ"),
        "extractor_version": EXTRACTOR_VERSION,
        **result,
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2) + "\n")
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
