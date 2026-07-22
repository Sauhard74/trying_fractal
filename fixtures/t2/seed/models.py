"""The Task model."""

from datetime import datetime


class Task:
    """A single to-do item."""

    def __init__(self, id, title, done=False, created_at=None):
        self.id = id
        self.title = title
        self.done = done
        self.created_at = created_at or datetime.now().isoformat(timespec="seconds")

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "done": self.done,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            id=data["id"],
            title=data["title"],
            done=data["done"],
            created_at=data["created_at"],
        )
