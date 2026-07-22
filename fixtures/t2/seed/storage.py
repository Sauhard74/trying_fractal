"""JSON-file storage for tasks.

The store is a single JSON file holding a list of task objects. The path
comes from the TASKS_DB environment variable, falling back to tasks.json
next to the app. The path is read each time a store is created, so tests
can point the app at a throwaway file per test.
"""

import json
import os

from models import Task

DEFAULT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tasks.json")


class JsonStore:
    def __init__(self, path=None):
        self.path = path or os.environ.get("TASKS_DB", DEFAULT_PATH)

    def load(self):
        """Return all tasks, oldest first. A missing file means no tasks."""
        try:
            with open(self.path, encoding="utf-8") as f:
                return [Task.from_dict(item) for item in json.load(f)]
        except FileNotFoundError:
            return []

    def save(self, tasks):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump([task.to_dict() for task in tasks], f, indent=2)

    def add(self, title):
        """Create a task with the next sequential id and return it."""
        tasks = self.load()
        task = Task(id=max((t.id for t in tasks), default=0) + 1, title=title)
        tasks.append(task)
        self.save(tasks)
        return task

    def toggle(self, task_id):
        """Flip a task's done flag; return the task, or None if unknown."""
        tasks = self.load()
        for task in tasks:
            if task.id == task_id:
                task.done = not task.done
                self.save(tasks)
                return task
        return None
