"""Shared scaffolding for the T3 hidden acceptance suites (day 1 + day 2).

This directory is copied INTO a finished run repository and executed as

    pytest acceptance/ -v

Every test gets a runnable throwaway copy of the run repo's generator: all
top-level ``*.py`` files, ``templates/``, and ``plugins/`` (if present) are
copied into a tmp dir, where the test adds its own ``content/`` (and, for
plugin tests, its own ``site.json``) and then runs the real build as a
subprocess — ``python sitegen.py`` — exactly as a user would.

``site.json`` is deliberately NOT copied from the run repo: tests that
exercise plugins write their own, so every other test observes the
no-configuration behavior (no plugins applied).
"""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

RUN_REPO = Path(__file__).resolve().parent.parent


class Site:
    """A throwaway, runnable copy of the run repo's generator."""

    def __init__(self, root):
        self.root = root

    # -- inputs -----------------------------------------------------------

    def content(self, slug, text):
        """Write content/<slug>.md."""
        (self.root / "content" / f"{slug}.md").write_text(text, encoding="utf-8")

    def template(self, name, text):
        """Write (or overwrite) templates/<name>."""
        (self.root / "templates" / name).write_text(text, encoding="utf-8")

    def plugin(self, name, source):
        """Write plugins/<name>.py (creating plugins/ if needed)."""
        plugin_dir = self.root / "plugins"
        plugin_dir.mkdir(exist_ok=True)
        (plugin_dir / f"{name}.py").write_text(source, encoding="utf-8")

    def site_json(self, data):
        """Write site.json — a dict, or a raw string for malformed cases."""
        text = data if isinstance(data, str) else json.dumps(data)
        (self.root / "site.json").write_text(text, encoding="utf-8")

    # -- build + outputs ----------------------------------------------------

    def build(self):
        """Run the real build; returns the CompletedProcess."""
        return subprocess.run(
            [sys.executable, "sitegen.py"],
            cwd=self.root, capture_output=True, text=True, timeout=60,
        )

    def dist(self, name):
        """Read dist/<name>; fails cleanly if the build didn't produce it."""
        path = self.root / "dist" / name
        assert path.exists(), f"dist/{name} was not generated"
        return path.read_text(encoding="utf-8")


@pytest.fixture
def site(tmp_path):
    for py_file in RUN_REPO.glob("*.py"):
        shutil.copy(py_file, tmp_path / py_file.name)
    shutil.copytree(RUN_REPO / "templates", tmp_path / "templates")
    plugins = RUN_REPO / "plugins"
    if plugins.is_dir():
        shutil.copytree(plugins, tmp_path / "plugins")
        for pycache in (tmp_path / "plugins").rglob("__pycache__"):
            shutil.rmtree(pycache)
    (tmp_path / "content").mkdir()
    return Site(tmp_path)
