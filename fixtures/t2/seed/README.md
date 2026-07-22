# task tracker

A tiny to-do list web app. Python standard library only — no dependencies.

## Run

```
python3 app.py          # serves on http://localhost:8000/ ($PORT to change)
```

Tasks are stored in a JSON file: `$TASKS_DB` if set, else `tasks.json` next
to `app.py`.

## Routes

- `GET /` — HTML task list
- `POST /tasks` — add a task (form field `title`)
- `POST /tasks/<id>/toggle` — flip a task's done flag
- `GET /tasks.json` — all tasks as JSON

## Tests

```
python3 -m pytest tests/ -v
```
