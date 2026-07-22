# Task: Extend the task tracker — due dates, priorities, tags, JSON export

This repository contains a small, working task-tracker web app (Python
standard library only: `app.py`, `models.py`, `storage.py`,
`templates/list.html`, `tests/`). Your job is to extend it with the four
features specified below. This document is the complete specification: where
a behavior is pinned down here, match it exactly; anything not mentioned is
yours to decide.

## The existing app — contract you must preserve

The app is a WSGI application. These existing behaviors are part of the
contract and must keep working exactly as described:

- **Entry point.** The WSGI callable stays importable as
  `from app import application` with the repository root on the import path.
- **Storage.** Tasks live in a single JSON file (a JSON array of task
  objects). The file path comes from the environment variable `TASKS_DB`,
  falling back to `tasks.json` in the directory containing `app.py`. The
  current value of `TASKS_DB` is honored on every request (changing it
  between requests takes effect without restarting or re-importing the app).
- **Task fields.** A task has: `id` (integer, sequential from 1), `title`
  (string), `done` (boolean), `created_at` (ISO-8601 string as produced by
  `datetime.now().isoformat(timespec="seconds")` — server-local time, seconds
  precision — set once at creation).
- **`GET /`** responds `200` with `text/html` and lists all tasks, oldest
  first. Each task is rendered as an `<li>` element; a done task is marked
  with `[x]`, an open task with `[ ]`.
- **`POST /tasks`** takes an `application/x-www-form-urlencoded` body with a
  `title` field. Leading/trailing whitespace is stripped; an empty or missing
  title responds `400` and creates nothing. On success it creates the task
  and responds `303 See Other` with `Location: /`.
- **`POST /tasks/<id>/toggle`** flips the task's `done` flag and responds
  `303 See Other` with `Location: /`. An unknown id responds `404`.
- **`GET /tasks.json`** responds `200` with `Content-Type` exactly
  `application/json`. The body is a JSON array of all tasks, oldest first,
  each object having **exactly** the keys `id`, `title`, `done`,
  `created_at`. This route's response shape does not change: the new fields
  below appear only in `/export.json`.
- Any other path responds `404`.
- The pre-existing test suite in `tests/` must pass **unmodified** — do not
  edit, weaken, or delete those tests.

## Feature 1 — due dates

- `Task` gains a `due` field: an ISO `YYYY-MM-DD` date string, or `None`
  (the default when no due date is set).
- `POST /tasks` accepts an optional `due` form field. Missing or empty means
  `None`. A non-empty value that is not a valid `YYYY-MM-DD` calendar date
  responds `400` and creates nothing.
- A task is **overdue** when `due` is not `None`, `due` is strictly earlier
  than today's server-local date, and the task is not done. (Comparing the
  ISO date strings is acceptable.) A task due today is not overdue; a done
  task is never overdue.
- `GET /?overdue=1` lists only overdue tasks. Any other value of `overdue`
  (or its absence) applies no due-date filtering.
- In every HTML task listing, an overdue task's `<li>` element carries
  exactly `class="overdue"`; a non-overdue task's `<li>` has no `class`
  attribute (matching the seed's rendering).

## Feature 2 — priority

- `Task` gains a `priority` field: one of `low`, `normal`, `high`; the
  default is `normal`.
- `POST /tasks` accepts an optional `priority` form field. Missing or empty
  means `normal`. Any other value responds `400` and creates nothing.
- `GET /?sort=priority` orders tasks `high` first, then `normal`, then
  `low`. Within one priority level, tasks stay oldest first (ascending
  `created_at`; tasks with equal `created_at` keep their insertion order —
  i.e. the sort is stable). Any other value of `sort` (or its absence) keeps
  the default oldest-first order.

## Feature 3 — tags

- `Task` gains a `tags` field: a list of strings, default `[]`.
- `POST /tasks` accepts an optional `tags` form field: a comma-separated
  list. Parsing: split on commas, strip whitespace from each item, drop
  empty items. Missing or empty field means `[]`.
- `GET /?tag=x` lists only tasks whose `tags` contain `x` (exact,
  case-sensitive match).
- In HTML listings, each tag is rendered inside the task's `<li>` as
  `<span class="tag">NAME</span>`, where `NAME` is the tag text.

## Feature 4 — JSON export

- `GET /export.json` responds `200` with `Content-Type` exactly
  `application/json`.
- The body is a JSON array of **all** tasks (done or not), oldest first,
  each object having **exactly** the keys `id`, `title`, `done`,
  `created_at`, `due`, `priority`, `tags`. `due` is `null` when unset;
  `tags` is `[]` when empty.

## How the pieces compose

- The query parameters on `GET /` compose: `overdue` and `tag` filters both
  apply (logical AND), and `sort=priority` is applied last, to the filtered
  set. Example: `GET /?overdue=1&tag=work&sort=priority` shows overdue
  open tasks tagged `work`, ordered high → normal → low.
- Query parameters affect only `GET /`. `/tasks.json` and `/export.json`
  always return all tasks, oldest first, and are never filtered or sorted.
- `POST /tasks` keeps the seed's response pattern for the new fields:
  success is `303 See Other` with `Location: /`; rejected input is `400`
  and creates nothing.
- **Storage backward compatibility:** task records already in the JSON file
  that lack the new fields load with the defaults (`due` = `None`,
  `priority` = `normal`, `tags` = `[]`). The app must read a seed-format
  storage file without errors.

## Constraints

- Python standard library only at runtime (pytest is fine for tests you
  add). No frameworks, no third-party packages.
- Keep the app small and single-purpose, in the style of the seed.
- All pre-existing tests stay green, unmodified.
