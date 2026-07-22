"""A tiny task-tracker web app. Standard library only.

Run:   python3 app.py            (serves on $PORT, default 8000)
Data:  JSON file at $TASKS_DB    (default: tasks.json next to this file)
"""

import json
import os
import re
from string import Template
from urllib.parse import parse_qs
from wsgiref.simple_server import make_server

from storage import JsonStore

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

with open(os.path.join(BASE_DIR, "templates", "list.html"), encoding="utf-8") as f:
    LIST_TEMPLATE = Template(f.read())


def render_list(tasks):
    rows = []
    for task in tasks:
        marker = "x" if task.done else " "
        rows.append(
            f"<li>[{marker}] {task.title} "
            f'<form method="post" action="/tasks/{task.id}/toggle" style="display:inline">'
            f"<button>toggle</button></form></li>"
        )
    return LIST_TEMPLATE.substitute(items="\n".join(rows))


def respond(start_response, status, body="", content_type="text/html; charset=utf-8"):
    payload = body.encode("utf-8")
    start_response(
        status, [("Content-Type", content_type), ("Content-Length", str(len(payload)))]
    )
    return [payload]


def redirect(start_response):
    start_response("303 See Other", [("Location", "/"), ("Content-Length", "0")])
    return [b""]


def read_form(environ):
    length = int(environ.get("CONTENT_LENGTH") or 0)
    raw = environ["wsgi.input"].read(length).decode("utf-8")
    return parse_qs(raw)


def application(environ, start_response):
    store = JsonStore()  # the TASKS_DB path is read here, on every request
    method = environ["REQUEST_METHOD"]
    path = environ["PATH_INFO"]

    if method == "GET" and path == "/":
        return respond(start_response, "200 OK", render_list(store.load()))

    if method == "GET" and path == "/tasks.json":
        tasks = [task.to_dict() for task in store.load()]
        return respond(start_response, "200 OK", json.dumps(tasks), "application/json")

    if method == "POST" and path == "/tasks":
        title = read_form(environ).get("title", [""])[0].strip()
        if not title:
            return respond(
                start_response, "400 Bad Request", "title is required\n",
                "text/plain; charset=utf-8",
            )
        store.add(title)
        return redirect(start_response)

    toggle = re.fullmatch(r"/tasks/(\d+)/toggle", path)
    if method == "POST" and toggle:
        if store.toggle(int(toggle.group(1))) is None:
            return respond(
                start_response, "404 Not Found", "no such task\n",
                "text/plain; charset=utf-8",
            )
        return redirect(start_response)

    return respond(
        start_response, "404 Not Found", "not found\n", "text/plain; charset=utf-8"
    )


def main():
    port = int(os.environ.get("PORT", "8000"))
    print(f"Serving on http://localhost:{port}/ — storage: {JsonStore().path}")
    make_server("", port, application).serve_forever()


if __name__ == "__main__":
    main()
