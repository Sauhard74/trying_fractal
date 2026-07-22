"""Tests for the task-tracker app.

Run from the repository root:  python3 -m pytest tests/ -v

The app is exercised in-process: each test points TASKS_DB at a throwaway
file and invokes the WSGI callable directly (no server, no network).
"""

import io
import json
import sys
from datetime import datetime
from pathlib import Path
from urllib.parse import urlencode

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import application


@pytest.fixture(autouse=True)
def fresh_db(tmp_path, monkeypatch):
    """Point the app at a throwaway storage file for each test."""
    monkeypatch.setenv("TASKS_DB", str(tmp_path / "tasks.json"))


def request(method, path, form=None):
    """Invoke the WSGI app in-process; return (status, headers, body)."""
    body = urlencode(form or {}).encode("utf-8")
    environ = {
        "REQUEST_METHOD": method,
        "PATH_INFO": path,
        "QUERY_STRING": "",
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
    return captured["status"], dict(captured["headers"]), payload


def test_create_task_then_listed_in_html():
    status, headers, _ = request("POST", "/tasks", {"title": "Buy milk"})
    assert status.startswith("303")
    assert headers["Location"] == "/"

    status, _, body = request("GET", "/")
    assert status.startswith("200")
    assert "Buy milk" in body


def test_create_task_requires_title():
    status, _, _ = request("POST", "/tasks", {"title": "   "})
    assert status.startswith("400")

    status, _, _ = request("POST", "/tasks", {})  # title field missing entirely
    assert status.startswith("400")

    _, _, body = request("GET", "/tasks.json")
    assert json.loads(body) == []


def test_toggle_task():
    request("POST", "/tasks", {"title": "Water plants"})

    status, headers, _ = request("POST", "/tasks/1/toggle")
    assert status.startswith("303")
    assert headers["Location"] == "/"

    _, _, body = request("GET", "/tasks.json")
    assert json.loads(body)[0]["done"] is True

    request("POST", "/tasks/1/toggle")
    _, _, body = request("GET", "/tasks.json")
    assert json.loads(body)[0]["done"] is False


def test_toggle_unknown_task_is_404():
    status, _, _ = request("POST", "/tasks/99/toggle")
    assert status.startswith("404")


def test_tasks_json_roundtrip():
    request("POST", "/tasks", {"title": "First"})
    request("POST", "/tasks", {"title": "Second"})

    status, headers, body = request("GET", "/tasks.json")
    assert status.startswith("200")
    assert headers["Content-Type"] == "application/json"

    tasks = json.loads(body)
    assert [t["id"] for t in tasks] == [1, 2]
    assert [t["title"] for t in tasks] == ["First", "Second"]
    assert all(set(t) == {"id", "title", "done", "created_at"} for t in tasks)
    assert all(t["done"] is False for t in tasks)
    for t in tasks:
        datetime.fromisoformat(t["created_at"])  # must be a valid ISO-8601 string


def test_html_list_marks_done_tasks():
    request("POST", "/tasks", {"title": "Finished thing"})
    request("POST", "/tasks/1/toggle")

    _, _, body = request("GET", "/")
    assert "[x] Finished thing" in body


def test_unknown_path_is_404():
    status, _, _ = request("GET", "/nope")
    assert status.startswith("404")
