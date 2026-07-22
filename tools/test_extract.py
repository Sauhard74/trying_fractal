"""Unit + integration tests for tools/extract.py (run-metrics extractor).

Synthetic fixtures only: a tiny git repo in tmp_path, a synthetic WAL-mode
SQLite DB mirroring the real fractal schema subset (docs/setup-notes.md
section 7) — including a live-writer case and a copied-without-shm case — a
synthetic claude.json (section 3), and synthetic session JSONL transcripts
including a duplicated-message-id case.
"""

import json
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))

import extract  # noqa: E402


# --------------------------------------------------------------------------
# fixture helpers
# --------------------------------------------------------------------------

def git(repo, *args):
    """Run a git command in `repo` with a deterministic identity."""
    return subprocess.run(
        ["git", "-C", str(repo), "-c", "user.email=t@example.com",
         "-c", "user.name=Test", *args],
        check=True, capture_output=True, text=True,
    ).stdout.strip()


def make_git_repo(path):
    """Repo on branch `main`: seed commit, then two work commits.

    seed: a.txt = one/two/three
    c2:   a.txt +four +five; new b.txt = x/y
    c3:   a.txt -two; b.txt +z
    """
    path.mkdir(parents=True)
    git(path, "init", "-q", "-b", "main")
    (path / "a.txt").write_text("one\ntwo\nthree\n")
    git(path, "add", "-A")
    git(path, "commit", "-q", "-m", "seed")
    seed = git(path, "rev-parse", "HEAD")

    (path / "a.txt").write_text("one\ntwo\nthree\nfour\nfive\n")
    (path / "b.txt").write_text("x\ny\n")
    git(path, "add", "-A")
    git(path, "commit", "-q", "-m", "work 1")

    (path / "a.txt").write_text("one\nthree\nfour\nfive\n")
    (path / "b.txt").write_text("x\ny\nz\n")
    git(path, "add", "-A")
    git(path, "commit", "-q", "-m", "work 2")
    head = git(path, "rev-parse", "HEAD")
    return path, seed, head


DB_SCHEMA = """
CREATE TABLE nodes (
    node_id INTEGER PRIMARY KEY, node TEXT NOT NULL UNIQUE, title TEXT,
    status TEXT NOT NULL, max_cost REAL, max_depth INTEGER,
    max_children INTEGER, max_descendants INTEGER,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE TABLE runs (
    run_id INTEGER PRIMARY KEY, node TEXT NOT NULL, parent_run_id INTEGER,
    agent TEXT, max_cost REAL, status TEXT NOT NULL, exit_code INTEGER,
    metadata TEXT NOT NULL DEFAULT '', started_at TEXT NOT NULL, ended_at TEXT
);
CREATE TABLE iters (
    iter_id INTEGER PRIMARY KEY, node TEXT NOT NULL, run_id INTEGER NOT NULL,
    iter INTEGER NOT NULL, agent TEXT, model TEXT, session TEXT,
    status TEXT NOT NULL, exit_code INTEGER, metadata TEXT NOT NULL DEFAULT '',
    started_at TEXT NOT NULL, ended_at TEXT
);
CREATE TABLE steps (
    step_id INTEGER PRIMARY KEY, node TEXT NOT NULL, iter_id INTEGER NOT NULL,
    run_id INTEGER NOT NULL, step INTEGER NOT NULL, step_name TEXT NOT NULL,
    agent TEXT, model TEXT, session TEXT, status TEXT NOT NULL,
    exit_code INTEGER, cost REAL, approved TEXT,
    metadata TEXT NOT NULL DEFAULT '', started_at TEXT NOT NULL, ended_at TEXT
);
CREATE TABLE events (
    event_id INTEGER PRIMARY KEY, node TEXT NOT NULL, step_id INTEGER,
    iter_id INTEGER, run_id INTEGER, event TEXT NOT NULL,
    actor TEXT NOT NULL DEFAULT '', status TEXT NOT NULL, exit_code INTEGER,
    metadata TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE TABLE signals (
    signal_id INTEGER PRIMARY KEY, node TEXT NOT NULL, run_id INTEGER NOT NULL,
    signal TEXT NOT NULL, metadata TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE TABLE messages (
    message_id INTEGER PRIMARY KEY, node TEXT NOT NULL,
    message_uuid TEXT NOT NULL UNIQUE, channel TEXT NOT NULL,
    sender TEXT NOT NULL, subject TEXT NOT NULL, data TEXT NOT NULL,
    priority INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
"""

T = "2026-07-22T10:00:00.000Z"


def make_fractal_db(path):
    """Synthetic fractal DB: 3 nodes (depth 2), 2 runs, 3 iters, 4 steps,
    4 events (2 spawn), 1 signal, 2 messages. Sessions sess-1/sess-2/sess-gone.
    Runs span 10:00:00Z -> 10:09:30Z (570 s). Created in WAL mode like the
    real DB (docs/setup-notes.md section 7)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.executescript(DB_SCHEMA)
    conn.executemany(
        "INSERT INTO nodes (node_id, node, title, status, max_cost, max_depth,"
        " max_children, max_descendants, created_at) VALUES (?,?,?,?,?,?,?,?,?)",
        [
            (1, "main", "User Node", "completed", None, None, None, None,
             "2026-07-22T09:59:00.000Z"),
            (2, "main.a", "Node A", "completed", 1.5, 1, 2, None,
             "2026-07-22T09:59:30.000Z"),
            (3, "main.a.b", "Node B", "killed", None, None, None, None,
             "2026-07-22T10:00:30.000Z"),
        ],
    )
    conn.executemany(
        "INSERT INTO runs (run_id, node, parent_run_id, agent, max_cost,"
        " status, exit_code, metadata, started_at, ended_at)"
        " VALUES (?,?,?,?,?,?,?,?,?,?)",
        [
            (1, "main.a", None, "claude", None, "completed", 0, "",
             "2026-07-22T10:00:00.000Z", "2026-07-22T10:05:00.000Z"),
            (2, "main.a.b", None, "claude", None, "killed", 1, "",
             "2026-07-22T10:01:00.000Z", "2026-07-22T10:09:30.000Z"),
        ],
    )
    conn.executemany(
        "INSERT INTO iters (iter_id, node, run_id, iter, agent, model,"
        " session, status, exit_code, metadata, started_at, ended_at)"
        " VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
        [
            (1, "main.a", 1, 1, "claude", "moonshotai/kimi-k3", "sess-1",
             "completed", 0, "", "2026-07-22T10:00:05.000Z",
             "2026-07-22T10:02:00.000Z"),
            (2, "main.a", 1, 2, "claude", "moonshotai/kimi-k3", "sess-1",
             "completed", 0, "", "2026-07-22T10:02:05.000Z",
             "2026-07-22T10:04:30.000Z"),
            (3, "main.a.b", 2, 1, "claude", "moonshotai/kimi-k3", "sess-2",
             "completed", 0, "", "2026-07-22T10:01:05.000Z",
             "2026-07-22T10:03:00.000Z"),
        ],
    )
    conn.executemany(
        "INSERT INTO steps (step_id, node, iter_id, run_id, step, step_name,"
        " agent, model, session, status, exit_code, cost, approved, metadata,"
        " started_at, ended_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        [
            (1, "main.a", 1, 1, 0, "PREPARE", "claude", "moonshotai/kimi-k3",
             "sess-1", "completed", 0, None, None, "",
             "2026-07-22T10:00:05.000Z", "2026-07-22T10:00:30.000Z"),
            (2, "main.a", 1, 1, 1, "PLAN", "claude", "moonshotai/kimi-k3",
             "sess-1", "completed", 0, None, None, "",
             "2026-07-22T10:00:30.000Z", "2026-07-22T10:01:30.000Z"),
            (3, "main.a", 2, 1, 0, "PREPARE", "claude", "moonshotai/kimi-k3",
             "sess-1", "completed", 0, 0.25, None, "",
             "2026-07-22T10:02:05.000Z", "2026-07-22T10:02:30.000Z"),
            (4, "main.a.b", 3, 2, 0, "PREPARE", "claude", "moonshotai/kimi-k3",
             "sess-gone", "completed", 0, None, None, "",
             "2026-07-22T10:01:05.000Z", "2026-07-22T10:01:30.000Z"),
        ],
    )
    conn.executemany(
        "INSERT INTO events (event_id, node, step_id, iter_id, run_id, event,"
        " actor, status, exit_code, metadata, created_at)"
        " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        [
            (1, "main", None, None, None, "init", "", "ok", None, "",
             "2026-07-22T09:59:00.000Z"),
            (2, "main", None, None, None, "spawn", "", "ok", None, "",
             "2026-07-22T09:59:30.000Z"),
            (3, "main.a", None, None, None, "spawn", "", "ok", None, "",
             "2026-07-22T10:00:30.000Z"),
            (4, "main.a", None, None, 1, "finish", "", "completed", 0, "",
             "2026-07-22T10:05:00.000Z"),
        ],
    )
    conn.execute("INSERT INTO signals (signal_id, node, run_id, signal)"
                 " VALUES (1, 'main.a', 1, 'pause')")
    conn.executemany(
        "INSERT INTO messages (message_id, node, message_uuid, channel,"
        " sender, subject, data, priority) VALUES (?,?,?,?,?,?,?,?)",
        [
            (1, "main", "uuid-1", "general", "main.a", "hello", "body", 1),
            (2, "main", "uuid-2", "general", "main.a.b", "re", "body", 1),
        ],
    )
    conn.commit()
    conn.close()
    return path


def write_session_jsonl(path, events):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as fh:
        for ev in events:
            if ev is None:
                fh.write("\n")  # blank line tolerance
            else:
                fh.write(json.dumps(ev) + "\n")
    return path


def assistant_event(mid, model, **usage):
    return {"type": "assistant",
            "message": {"id": mid, "model": model, "usage": usage}}


SESS_1_EVENTS = [
    {"type": "user", "message": {"role": "user", "content": "hi"}},
    assistant_event("m1", "moonshotai/kimi-k3", input_tokens=100,
                    output_tokens=10, cache_read_input_tokens=5,
                    cache_creation_input_tokens=2),
    # streaming duplicate of m1 — the LAST record is the full one
    assistant_event("m1", "moonshotai/kimi-k3", input_tokens=100,
                    output_tokens=40, cache_read_input_tokens=5,
                    cache_creation_input_tokens=2),
    assistant_event("m2", "moonshotai/kimi-k3", input_tokens=200,
                    output_tokens=20, cache_read_input_tokens=0,
                    cache_creation_input_tokens=0),
    {"type": "queue-operation", "operation": "enqueue"},
    None,
]

SESS_2_EVENTS = [
    assistant_event("m9", "moonshotai/kimi-k3", input_tokens=50,
                    output_tokens=5, cache_read_input_tokens=1,
                    cache_creation_input_tokens=0),
]

CLAUDE_JSON = {
    "type": "result", "subtype": "success", "is_error": False,
    "duration_ms": 67532, "duration_api_ms": 47271, "num_turns": 4,
    "total_cost_usd": 0.167949, "session_id": "abc-123",
    "stop_reason": "end_turn", "result": "done",
    "usage": {"input_tokens": 21404, "output_tokens": 553,
              "cache_read_input_tokens": 94208,
              "cache_creation_input_tokens": 1200},
    "modelUsage": {"moonshotai/kimi-k3[1m]": {
        "inputTokens": 21404, "outputTokens": 553,
        "cacheReadInputTokens": 94208, "cacheCreationInputTokens": 1200,
        "costUSD": 0.167949, "contextWindow": 1048576}},
}


def make_fractal_run_dir(tmp_path):
    """Full synthetic fractal run dir: repo (git, main) + DB + worktree +
    wiki. Returns (run_dir, repo)."""
    run_dir = tmp_path / "t9-fractal"
    repo, seed, _ = make_git_repo(run_dir / "repo")
    make_fractal_db(repo / ".fractal" / "main" / ".db")

    git(repo, "worktree", "add", "-q", str(repo / ".worktrees" / "main.a"),
        "-b", "main.a", "main")
    wt = repo / ".worktrees" / "main.a"
    (wt / "w.txt").write_text("a\nb\nc\n")
    git(wt, "add", "-A")
    git(wt, "commit", "-q", "-m", "node a work")

    (repo / "wiki" / "notes").mkdir(parents=True)
    (repo / "wiki" / "_index.md").write_text("# Index\n")
    (repo / "wiki" / "notes" / "page_one.md").write_text("# Page\n\nbody\n")
    (repo / "wiki" / ".wiki" / "cache").mkdir(parents=True)
    (repo / "wiki" / ".wiki" / "settings.json").write_text("{}")
    (repo / "wiki" / ".wiki" / "cache" / "hidden.md").write_text("nope\n")
    return run_dir, repo


def make_projects_root(tmp_path):
    root = tmp_path / "projects"
    write_session_jsonl(root / "-slug-one" / "sess-1.jsonl", SESS_1_EVENTS)
    write_session_jsonl(root / "-slug-two" / "sess-2.jsonl", SESS_2_EVENTS)
    return root


# --------------------------------------------------------------------------
# git_stats
# --------------------------------------------------------------------------

class TestGitStats:
    def test_counts_commits_and_diff(self, tmp_path):
        repo, seed, head = make_git_repo(tmp_path / "repo")
        stats = extract.git_stats(repo, seed)
        assert stats["base"] == seed
        assert stats["head"] == head
        assert stats["commit_count"] == 2
        assert len(stats["commits"]) == 2
        assert any("work 2" in c for c in stats["commits"])
        assert stats["files_changed"] == 2
        assert stats["insertions"] == 5
        assert stats["deletions"] == 1

    def test_empty_range_is_zeros(self, tmp_path):
        repo, _, head = make_git_repo(tmp_path / "repo")
        stats = extract.git_stats(repo, head)
        assert stats["commit_count"] == 0
        assert stats["commits"] == []
        assert stats["files_changed"] == 0
        assert stats["insertions"] == 0
        assert stats["deletions"] == 0

    def test_bad_base_raises(self, tmp_path):
        repo, _, _ = make_git_repo(tmp_path / "repo")
        with pytest.raises(RuntimeError):
            extract.git_stats(repo, "0" * 40)


# --------------------------------------------------------------------------
# parse_baseline_json
# --------------------------------------------------------------------------

class TestParseBaselineJson:
    def test_full_fields(self, tmp_path):
        p = tmp_path / "claude.json"
        p.write_text(json.dumps(CLAUDE_JSON))
        parsed = extract.parse_baseline_json(p)
        assert parsed["cost_usd"] == pytest.approx(0.167949)
        assert parsed["wall_clock_s"] == pytest.approx(67.532)
        assert parsed["api_time_s"] == pytest.approx(47.271)
        assert parsed["num_turns"] == 4
        assert parsed["session_id"] == "abc-123"
        assert parsed["is_error"] is False
        assert parsed["tokens"] == {
            "input_tokens": 21404, "output_tokens": 553,
            "cache_read_input_tokens": 94208,
            "cache_creation_input_tokens": 1200,
        }
        assert parsed["models_seen"] == ["moonshotai/kimi-k3[1m]"]
        assert parsed["model_usage"]["moonshotai/kimi-k3[1m]"]["costUSD"] \
            == pytest.approx(0.167949)

    def test_missing_usage_keys_default_zero(self, tmp_path):
        p = tmp_path / "claude.json"
        p.write_text(json.dumps({"type": "result", "is_error": True}))
        parsed = extract.parse_baseline_json(p)
        assert parsed["tokens"] == {
            "input_tokens": 0, "output_tokens": 0,
            "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0,
        }
        assert parsed["cost_usd"] is None
        assert parsed["wall_clock_s"] is None
        assert parsed["models_seen"] == []


# --------------------------------------------------------------------------
# sqlite_dump / tree_metrics / wall_clock
# --------------------------------------------------------------------------

class TestSqliteDump:
    def test_row_counts_costs_and_rows(self, tmp_path):
        db = make_fractal_db(tmp_path / ".db")
        dump = extract.sqlite_dump(db)
        assert dump["row_counts"] == {
            "nodes": 3, "runs": 2, "iters": 3, "steps": 4,
            "events": 4, "signals": 1, "messages": 2,
        }
        assert dump["steps_cost_total"] == pytest.approx(0.25)
        assert dump["steps_with_cost"] == 1
        assert [n["node"] for n in dump["nodes"]] == \
            ["main", "main.a", "main.a.b"]
        assert dump["iters"][0]["session"] == "sess-1"
        assert dump["steps"][2]["cost"] == pytest.approx(0.25)

    def test_missing_db_raises(self, tmp_path):
        with pytest.raises(extract.ExtractError):
            extract.sqlite_dump(tmp_path / "nope" / ".db")

    def test_corrupt_db_raises_extract_error(self, tmp_path):
        db = tmp_path / ".db"
        db.write_bytes(b"this is not a sqlite database")
        with pytest.raises(extract.ExtractError, match="cannot read"):
            extract.sqlite_dump(db)

    def test_fixture_db_is_wal_mode(self, tmp_path):
        db = make_fractal_db(tmp_path / ".db")
        mode = sqlite3.connect(db).execute(
            "PRAGMA journal_mode").fetchone()[0]
        assert mode == "wal"

    def test_reads_wal_db_with_live_writer(self, tmp_path):
        """Run-day condition: the fractal process may still hold the DB open
        with uncheckpointed data sitting in the -wal file. A concurrent
        reader must see the committed rows."""
        db = tmp_path / ".db"
        writer = sqlite3.connect(db)
        writer.execute("PRAGMA journal_mode=WAL")
        writer.executescript(DB_SCHEMA)
        writer.execute(
            "INSERT INTO nodes (node_id, node, title, status, created_at)"
            " VALUES (1, 'main', 'User Node', 'active', ?)", (T,))
        writer.commit()
        try:
            assert (tmp_path / ".db-wal").exists()  # not yet checkpointed
            dump = extract.sqlite_dump(db)
            assert dump["row_counts"]["nodes"] == 1
            assert dump["nodes"][0]["status"] == "active"
        finally:
            writer.close()

    def test_reads_wal_copy_without_shm(self, tmp_path):
        """Artifacts copied without the -shm sidecar (.db + .db-wal only):
        the read-only open cannot rebuild the wal-index, so sqlite_dump must
        fall back to a normal connection and still read every row."""
        src = tmp_path / "src" / ".db"
        src.parent.mkdir()
        writer = sqlite3.connect(src)
        writer.execute("PRAGMA journal_mode=WAL")
        writer.executescript(DB_SCHEMA)
        writer.execute(
            "INSERT INTO nodes (node_id, node, title, status, created_at)"
            " VALUES (1, 'main', 'User Node', 'completed', ?)", (T,))
        writer.commit()
        dst = tmp_path / "dst" / ".db"
        dst.parent.mkdir()
        shutil.copy(src, dst)
        shutil.copy(f"{src}-wal", f"{dst}-wal")  # deliberately no -shm
        try:
            dump = extract.sqlite_dump(dst)
            assert dump["row_counts"]["nodes"] == 1
            assert dump["nodes"][0]["node"] == "main"
        finally:
            writer.close()


class TestTreeMetrics:
    def test_depth_iters_models_spawn(self, tmp_path):
        db = make_fractal_db(tmp_path / ".db")
        tree = extract.tree_metrics(extract.sqlite_dump(db))
        assert tree["node_count"] == 3
        assert tree["max_depth"] == 2
        assert tree["total_iters"] == 3
        assert tree["per_node_iters"] == {"main.a": 2, "main.a.b": 1}
        assert tree["spawn_events"] == 2
        assert tree["node_statuses"] == {
            "main": "completed", "main.a": "completed", "main.a.b": "killed",
        }
        assert tree["models_seen"] == ["moonshotai/kimi-k3"]


class TestWallClock:
    def test_min_start_to_max_end(self, tmp_path):
        db = make_fractal_db(tmp_path / ".db")
        wall = extract.wall_clock_from_dump(extract.sqlite_dump(db))
        assert wall == pytest.approx(570.0)

    def test_empty_db_returns_none(self, tmp_path):
        conn = sqlite3.connect(tmp_path / ".db")
        conn.executescript(DB_SCHEMA)
        conn.close()
        assert extract.wall_clock_from_dump(
            extract.sqlite_dump(tmp_path / ".db")) is None


# --------------------------------------------------------------------------
# session JSONL rehydration
# --------------------------------------------------------------------------

class TestParseSessionJsonl:
    def test_dedupe_by_message_id_last_wins(self, tmp_path):
        p = write_session_jsonl(tmp_path / "s.jsonl", SESS_1_EVENTS)
        parsed = extract.parse_session_jsonl(p)
        assert parsed["tokens"] == {
            "input_tokens": 300, "output_tokens": 60,
            "cache_read_input_tokens": 5, "cache_creation_input_tokens": 2,
        }
        assert parsed["assistant_messages"] == 2
        assert parsed["usage_events"] == 3
        assert parsed["duplicate_events"] == 1
        assert parsed["models_seen"] == ["moonshotai/kimi-k3"]

    def test_skips_non_assistant_and_blank_lines(self, tmp_path):
        p = write_session_jsonl(tmp_path / "s.jsonl", [
            {"type": "user", "message": {"role": "user"}},
            {"type": "last-prompt"},
            None,
        ])
        parsed = extract.parse_session_jsonl(p)
        assert parsed["tokens"]["input_tokens"] == 0
        assert parsed["assistant_messages"] == 0
        assert parsed["usage_events"] == 0

    def test_malformed_line_skipped(self, tmp_path):
        p = tmp_path / "s.jsonl"
        p.write_text("{not json}\n" + json.dumps(SESS_2_EVENTS[0]) + "\n")
        parsed = extract.parse_session_jsonl(p)
        assert parsed["tokens"]["input_tokens"] == 50
        assert parsed["skipped_lines"] == 1


class TestFindSessionTranscript:
    def test_finds_across_project_slugs(self, tmp_path):
        root = make_projects_root(tmp_path)
        found = extract.find_session_transcript(root, "sess-2")
        assert found is not None
        assert found.name == "sess-2.jsonl"
        assert extract.find_session_transcript(root, "nope") is None

    def test_missing_root_returns_none(self, tmp_path):
        assert extract.find_session_transcript(
            tmp_path / "nope", "sess-1") is None


# --------------------------------------------------------------------------
# wiki_snapshot
# --------------------------------------------------------------------------

class TestWikiSnapshot:
    def test_lists_pages_skips_dotwiki(self, tmp_path):
        _, repo = make_fractal_run_dir(tmp_path)
        snap = extract.wiki_snapshot(repo / "wiki")
        assert snap["wiki_present"] is True
        assert snap["page_count"] == 2
        paths = [p["path"] for p in snap["pages"]]
        assert paths == ["_index.md", "notes/page_one.md"]
        expected = len("# Index\n".encode()) + len("# Page\n\nbody\n".encode())
        assert snap["total_bytes"] == expected

    def test_missing_dir(self, tmp_path):
        snap = extract.wiki_snapshot(tmp_path / "no-wiki")
        assert snap == {"wiki_present": False, "page_count": 0,
                        "total_bytes": 0, "pages": []}


# --------------------------------------------------------------------------
# CLI end-to-end
# --------------------------------------------------------------------------

EXPECTED_TOP_KEYS = {
    "run_id", "mode", "extracted_at", "extractor_version", "wall_clock_s",
    "tokens", "cost_usd", "git", "tree", "wiki", "sessions", "baseline",
    "notes",
}


class TestCliFractal:
    def test_end_to_end(self, tmp_path, capsys):
        run_dir, repo = make_fractal_run_dir(tmp_path)
        projects = make_projects_root(tmp_path)
        out = tmp_path / "out.json"
        rc = extract.main([str(run_dir), "--mode", "fractal",
                           "--out", str(out),
                           "--claude-projects", str(projects)])
        assert rc == 0
        data = json.loads(out.read_text())

        assert set(data.keys()) == EXPECTED_TOP_KEYS
        assert data["run_id"] == "t9-fractal"
        assert data["mode"] == "fractal"
        assert data["wall_clock_s"] == pytest.approx(570.0)

        # tokens rehydrated from sess-1 + sess-2 transcripts
        assert data["tokens"] == {
            "input_tokens": 350, "output_tokens": 65,
            "cache_read_input_tokens": 6, "cache_creation_input_tokens": 2,
        }
        assert data["cost_usd"] is None  # kimi-k3 unpriced; tokens are truth

        sessions = {s["session_id"]: s for s in data["sessions"]}
        assert set(sessions) == {"sess-1", "sess-2", "sess-gone"}
        assert sessions["sess-1"]["found"] is True
        assert sessions["sess-1"]["duplicate_events"] == 1
        assert sessions["sess-gone"]["found"] is False
        assert sessions["sess-gone"]["tokens"] is None

        tree = data["tree"]
        assert tree["metrics"]["node_count"] == 3
        assert tree["metrics"]["max_depth"] == 2
        assert tree["metrics"]["spawn_events"] == 2
        assert tree["db"]["row_counts"]["steps"] == 4
        assert tree["db"]["steps_cost_total"] == pytest.approx(0.25)

        wt = data["git"]["worktrees"]["main.a"]
        assert wt["commit_count"] == 1
        assert wt["files_changed"] == 1
        assert wt["insertions"] == 3
        assert data["git"]["base"] == "main"

        assert data["wiki"]["wiki_present"] is True
        assert data["wiki"]["page_count"] == 2
        assert data["baseline"] is None

    def test_missing_db_is_error(self, tmp_path, capsys):
        run_dir = tmp_path / "t9-fractal"
        make_git_repo(run_dir / "repo")  # repo but no .fractal/main/.db
        rc = extract.main([str(run_dir), "--mode", "fractal",
                           "--out", str(tmp_path / "o.json")])
        assert rc == 2
        assert "db" in capsys.readouterr().err.lower()

    def test_missing_wiki_is_flag_not_error(self, tmp_path):
        run_dir, repo = make_fractal_run_dir(tmp_path)
        shutil.rmtree(repo / "wiki")
        out = tmp_path / "out.json"
        rc = extract.main([str(run_dir), "--mode", "fractal",
                           "--out", str(out),
                           "--claude-projects", str(tmp_path / "none")])
        assert rc == 0
        data = json.loads(out.read_text())
        assert data["wiki"]["wiki_present"] is False
        assert data["wiki"]["pages"] == []


class TestCliBaseline:
    def test_end_to_end(self, tmp_path):
        run_dir = tmp_path / "t9-base"
        repo, seed, _ = make_git_repo(run_dir / "repo")
        (run_dir / "claude.json").write_text(json.dumps(CLAUDE_JSON))
        out = tmp_path / "out.json"
        rc = extract.main([str(run_dir), "--mode", "baseline",
                           "--out", str(out)])
        assert rc == 0
        data = json.loads(out.read_text())

        assert set(data.keys()) == EXPECTED_TOP_KEYS
        assert data["mode"] == "baseline"
        assert data["cost_usd"] == pytest.approx(0.167949)
        assert data["wall_clock_s"] == pytest.approx(67.532)
        assert data["tokens"]["input_tokens"] == 21404
        assert data["tokens"]["output_tokens"] == 553

        # base defaults to the repo root (seed) commit in baseline mode
        assert data["git"]["base"] == seed
        assert data["git"]["repo"]["commit_count"] == 2
        assert data["git"]["repo"]["files_changed"] == 2

        assert data["baseline"]["api_time_s"] == pytest.approx(47.271)
        assert data["baseline"]["num_turns"] == 4
        assert data["baseline"]["models_seen"] == ["moonshotai/kimi-k3[1m]"]
        sess = data["sessions"][0]
        # sessions entries carry the same keys in both modes
        assert sess["session_id"] == "abc-123"
        assert sess["source"] == "claude.json"
        assert sess["found"] is True
        assert sess["transcript"] is None
        assert sess["tokens"]["input_tokens"] == 21404
        assert sess["models_seen"] == ["moonshotai/kimi-k3[1m]"]
        assert data["tree"] is None
        assert data["wiki"] is None

    def test_explicit_base_flag(self, tmp_path):
        run_dir = tmp_path / "t9-base"
        repo, _, head = make_git_repo(run_dir / "repo")
        (run_dir / "claude.json").write_text(json.dumps(CLAUDE_JSON))
        out = tmp_path / "out.json"
        rc = extract.main([str(run_dir), "--mode", "baseline",
                           "--base", head, "--out", str(out)])
        assert rc == 0
        data = json.loads(out.read_text())
        assert data["git"]["base"] == head
        assert data["git"]["repo"]["commit_count"] == 0  # head..HEAD is empty

    def test_missing_claude_json_is_error(self, tmp_path, capsys):
        run_dir = tmp_path / "t9-base"
        make_git_repo(run_dir / "repo")
        rc = extract.main([str(run_dir), "--mode", "baseline",
                           "--out", str(tmp_path / "o.json")])
        assert rc == 2
        assert "claude.json" in capsys.readouterr().err

    def test_missing_repo_is_error(self, tmp_path, capsys):
        run_dir = tmp_path / "t9-base"
        run_dir.mkdir()
        (run_dir / "claude.json").write_text(json.dumps(CLAUDE_JSON))
        rc = extract.main([str(run_dir), "--mode", "baseline",
                           "--out", str(tmp_path / "o.json")])
        assert rc == 2
        assert "repo" in capsys.readouterr().err.lower()

    def test_malformed_claude_json_is_error(self, tmp_path, capsys):
        run_dir = tmp_path / "t9-base"
        make_git_repo(run_dir / "repo")
        (run_dir / "claude.json").write_text("{not valid json")
        rc = extract.main([str(run_dir), "--mode", "baseline",
                           "--out", str(tmp_path / "o.json")])
        assert rc == 2
        err = capsys.readouterr().err
        assert "claude.json" in err and "cannot parse" in err
