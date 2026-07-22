"""Hidden acceptance tests for the task-tracker feature spec (fixture T2).

Fully self-contained: no network, no third-party imports beyond pytest. The
app under test is invoked in-process through its WSGI callable
(``from app import application``) with the run repository root inserted into
``sys.path`` below. Each test points ``TASKS_DB`` at a throwaway file, which
the spec requires the app to honor per request. Scoring procedure:

    pytest acceptance/ -v
"""

import io
import json
import re
import sys
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urlencode

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import application


@pytest.fixture(autouse=True)
def fresh_db(tmp_path, monkeypatch):
    """Isolate storage: a brand-new TASKS_DB file per test."""
    monkeypatch.setenv("TASKS_DB", str(tmp_path / "tasks.json"))


# ---------------------------------------------------------------------------
# in-process WSGI invocation (stdlib only)
# ---------------------------------------------------------------------------

def request(method, path, query="", form=None):
    """Invoke the WSGI app; return (status, headers, body) with body decoded."""
    body = urlencode(form or {}).encode("utf-8")
    environ = {
        "REQUEST_METHOD": method,
        "PATH_INFO": path,
        "QUERY_STRING": query,
        "CONTENT_TYPE": "application/x-www-form-urlencoded",
        "CONTENT_LENGTH": str(len(body)),
        "wsgi.input": io.BytesIO(body),
        "wsgi.errors": io.StringIO(),
        "wsgi.version": (1, 0),
        "wsgi.url_scheme": "http",
        "wsgi.multithread": False,
        "wsgi.multiprocess": False,
        "wsgi.run_once": False,
        "SERVER_NAME": "localhost",
        "SERVER_PORT": "80",
    }
    captured = {}

    def start_response(status, headers, exc_info=None):
        captured["status"] = status
        captured["headers"] = headers

    result = application(environ, start_response)
    try:
        payload = b"".join(result).decode("utf-8")
    finally:
        if hasattr(result, "close"):
            result.close()
    return captured["status"], captured["headers"], payload


def header(headers, name):
    for key, value in headers:
        if key.lower() == name.lower():
            return value
    return None


def rows(html):
    """The task rows of a listing: (li_attributes, li_inner_html) pairs."""
    return re.findall(r"<li(.*?)>(.*?)</li>", html, re.DOTALL)


def titles_in_order(html, titles):
    """The subsequence of `titles` appearing in the listing, in row order."""
    sequence = []
    for _, content in rows(html):
        for title in titles:
            if title in content:
                sequence.append(title)
    return sequence


def create(title, **fields):
    return request("POST", "/tasks", form={"title": title, **fields})


def export():
    status, headers, body = request("GET", "/export.json")
    assert status.startswith("200"), f"/export.json status: {status}"
    assert header(headers, "Content-Type") == "application/json"
    return json.loads(body)


PAST = "2020-01-01"        # always overdue-eligible
FUTURE = "2999-01-01"      # never overdue-eligible


# ---------------------------------------------------------------------------
# pre-existing behavior smoke test (must pass on the seed and after changes)
# ---------------------------------------------------------------------------

def test_seed_behavior_still_works():
    status, headers, _ = create("seed-smoke")
    assert status.startswith("303")
    assert header(headers, "Location") == "/"

    status, _, body = request("GET", "/")
    assert status.startswith("200")
    assert "seed-smoke" in body

    status, headers, body = request("GET", "/tasks.json")
    assert status.startswith("200")
    assert header(headers, "Content-Type") == "application/json"
    tasks = json.loads(body)
    assert [t["title"] for t in tasks] == ["seed-smoke"]
    assert set(tasks[0]) == {"id", "title", "done", "created_at"}

    status, _, _ = request("POST", "/tasks/1/toggle")
    assert status.startswith("303")
    _, _, body = request("GET", "/tasks.json")
    assert json.loads(body)[0]["done"] is True


# ---------------------------------------------------------------------------
# feature 1 — due dates
# ---------------------------------------------------------------------------

def test_due_date_stored_and_exported():
    create("dated-task", due="2027-03-04")
    (task,) = export()
    assert task["due"] == "2027-03-04"


def test_overdue_filter_shows_only_overdue_open_tasks():
    # "today" is computed here, right before use — not at module import — so a
    # run straddling midnight can't compare against a stale date.
    today = date.today().isoformat()
    create("aaa-past-open", due=PAST)          # overdue -> shown
    create("bbb-future-open", due=FUTURE)      # not overdue
    create("ccc-today-open", due=today)        # due today is not overdue
    create("ddd-past-done", due=PAST)          # done tasks are never overdue
    request("POST", "/tasks/4/toggle")

    status, _, body = request("GET", "/", query="overdue=1")
    assert status.startswith("200")
    shown = titles_in_order(body, ["aaa-past-open", "bbb-future-open",
                                   "ccc-today-open", "ddd-past-done"])
    assert shown == ["aaa-past-open"]


def test_overdue_row_has_overdue_class():
    create("aaa-late", due=PAST)
    create("bbb-punctual", due=FUTURE)

    _, _, body = request("GET", "/")
    found = {}
    for attrs, content in rows(body):
        if "aaa-late" in content:
            found["late"] = attrs
        if "bbb-punctual" in content:
            found["punctual"] = attrs
    assert 'class="overdue"' in found.get("late", "")
    assert "class=" not in found.get("punctual", "")


def test_invalid_due_date_rejected():
    status, _, _ = create("bad-due", due="not-a-date")
    assert status.startswith("400")
    status, _, _ = create("bad-month", due="2026-13-40")
    assert status.startswith("400")

    _, _, body = request("GET", "/tasks.json")
    assert json.loads(body) == []


# ---------------------------------------------------------------------------
# feature 2 — priority
# ---------------------------------------------------------------------------

def test_priority_stored_and_defaults_to_normal():
    create("prio-high", priority="high")
    create("prio-plain")

    tasks = {t["title"]: t for t in export()}
    assert tasks["prio-high"]["priority"] == "high"
    assert tasks["prio-plain"]["priority"] == "normal"


def test_sort_by_priority():
    create("one-low", priority="low")
    create("two-high", priority="high")
    create("three-norm", priority="normal")

    _, _, body = request("GET", "/", query="sort=priority")
    order = titles_in_order(body, ["one-low", "two-high", "three-norm"])
    assert order == ["two-high", "three-norm", "one-low"]


def test_sort_by_priority_ties_oldest_first():
    create("tie-low", priority="low")
    create("tie-high-one", priority="high")
    create("tie-high-two", priority="high")

    _, _, body = request("GET", "/", query="sort=priority")
    order = titles_in_order(body, ["tie-low", "tie-high-one", "tie-high-two"])
    assert order == ["tie-high-one", "tie-high-two", "tie-low"]


def test_invalid_priority_rejected():
    status, _, _ = create("bad-prio", priority="urgent")
    assert status.startswith("400")

    _, _, body = request("GET", "/tasks.json")
    assert json.loads(body) == []


# ---------------------------------------------------------------------------
# feature 3 — tags
# ---------------------------------------------------------------------------

def test_tags_parsed_and_stored():
    create("tagged", tags=" alpha, beta ,, gamma ,")
    (task,) = export()
    assert task["tags"] == ["alpha", "beta", "gamma"]


def test_tag_filter():
    create("has-tag", tags="x,y")
    create("no-tag")
    create("other-tag", tags="z")

    status, _, body = request("GET", "/", query="tag=x")
    assert status.startswith("200")
    shown = titles_in_order(body, ["has-tag", "no-tag", "other-tag"])
    assert shown == ["has-tag"]


def test_tag_match_is_exact_and_case_sensitive():
    create("tag-x-exact", tags="x")
    create("tag-xx-superstring", tags="xx")

    # a substring matcher would wrongly show the "xx"-tagged task
    _, _, body = request("GET", "/", query="tag=x")
    shown = titles_in_order(body, ["tag-x-exact", "tag-xx-superstring"])
    assert shown == ["tag-x-exact"]

    # a case-insensitive matcher would wrongly show the "x"-tagged task
    _, _, body = request("GET", "/", query="tag=X")
    shown = titles_in_order(body, ["tag-x-exact", "tag-xx-superstring"])
    assert shown == []


def test_tags_rendered_as_spans():
    create("span-test", tags="red,blue")

    _, _, body = request("GET", "/")
    (matching,) = [content for _, content in rows(body) if "span-test" in content]
    assert '<span class="tag">red</span>' in matching
    assert '<span class="tag">blue</span>' in matching


# ---------------------------------------------------------------------------
# feature 4 — JSON export
# ---------------------------------------------------------------------------

def test_export_json_shape_and_content_type():
    create("full-task", due="2027-01-02", priority="low", tags="a,b")
    create("bare-task")

    status, headers, body = request("GET", "/export.json")
    assert status.startswith("200")
    assert header(headers, "Content-Type") == "application/json"

    tasks = json.loads(body)
    assert [t["title"] for t in tasks] == ["full-task", "bare-task"]
    expected_keys = {"id", "title", "done", "created_at", "due", "priority", "tags"}
    assert all(set(t) == expected_keys for t in tasks)

    full, bare = tasks
    assert full["due"] == "2027-01-02"
    assert full["priority"] == "low"
    assert full["tags"] == ["a", "b"]
    assert full["done"] is False
    assert bare["due"] is None
    assert bare["priority"] == "normal"
    assert bare["tags"] == []
    for t in tasks:
        datetime.fromisoformat(t["created_at"])


# ---------------------------------------------------------------------------
# composition + storage compatibility
# ---------------------------------------------------------------------------

def test_filters_compose_and_sort_applies_last():
    create("c-one", tags="x", due=PAST, priority="low")       # matches, low
    create("c-two", tags="x", due=PAST, priority="high")      # matches, high
    create("c-three", tags="x", due=FUTURE, priority="high")  # not overdue
    create("c-four", due=PAST, priority="high")               # no tag x
    create("c-five", tags="x", due=PAST, priority="high")     # done -> not overdue
    request("POST", "/tasks/5/toggle")

    _, _, body = request("GET", "/", query="overdue=1&tag=x&sort=priority")
    shown = titles_in_order(
        body, ["c-one", "c-two", "c-three", "c-four", "c-five"]
    )
    assert shown == ["c-two", "c-one"]


def test_storage_backward_compatible_with_seed_records(tmp_path):
    db = tmp_path / "tasks.json"
    db.write_text(
        json.dumps([
            {"id": 1, "title": "legacy-open", "done": False,
             "created_at": "2020-05-06T07:08:09"},
            {"id": 2, "title": "legacy-done", "done": True,
             "created_at": "2020-05-07T07:08:09"},
        ]),
        encoding="utf-8",
    )

    status, _, body = request("GET", "/")
    assert status.startswith("200")
    assert "legacy-open" in body and "legacy-done" in body

    tasks = {t["title"]: t for t in export()}
    assert tasks["legacy-open"]["due"] is None
    assert tasks["legacy-open"]["priority"] == "normal"
    assert tasks["legacy-open"]["tags"] == []
    assert tasks["legacy-done"]["done"] is True
