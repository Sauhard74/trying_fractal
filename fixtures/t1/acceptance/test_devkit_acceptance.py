"""Hidden acceptance tests for the devkit CLI (fixture T1).

Fully self-contained: every sample input is embedded here as a string literal
and written to a pytest ``tmp_path``; the CLI is exercised through the
installed ``devkit`` console script via subprocess. Scoring procedure:

    pip install -e . && pytest acceptance/ -v
"""

import os
import shutil
import subprocess
import sys


def _devkit():
    # Prefer the console script installed next to the Python running pytest
    # (covers running an env's pytest without activating it); otherwise
    # resolve `devkit` from PATH.
    sibling = os.path.join(os.path.dirname(sys.executable), "devkit")
    if os.path.exists(sibling):
        return sibling
    found = shutil.which("devkit")
    if found:
        return found
    return "devkit"  # let subprocess raise a clear FileNotFoundError


def run_devkit(*args):
    return subprocess.run(
        [_devkit(), *args], capture_output=True, encoding="utf-8", timeout=30
    )


def write_file(tmp_path, name, content):
    path = tmp_path / name
    path.write_text(content, encoding="utf-8")
    return path


# ---------------------------------------------------------------------------
# slugify
# ---------------------------------------------------------------------------

SLUGIFY_IN = "Hello, World!\nAlready-fine-123\n  Multiple   Spaces  \n!!!\nCafé Über\n"
SLUGIFY_OUT = "hello-world\nalready-fine-123\nmultiple-spaces\n\ncaf-ber\n"


def test_slugify_stdout(tmp_path):
    f = write_file(tmp_path, "lines.txt", SLUGIFY_IN)
    r = run_devkit("slugify", str(f))
    assert r.returncode == 0
    assert r.stdout == SLUGIFY_OUT
    # Input file is untouched without --inplace.
    assert f.read_text(encoding="utf-8") == SLUGIFY_IN


def test_slugify_inplace(tmp_path):
    f = write_file(tmp_path, "lines.txt", "Foo Bar!\nBaz Qux\n")
    r = run_devkit("slugify", str(f), "--inplace")
    assert r.returncode == 0
    assert r.stdout == ""
    assert f.read_text(encoding="utf-8") == "foo-bar\nbaz-qux\n"


def test_slugify_empty_file(tmp_path):
    f = write_file(tmp_path, "empty.txt", "")
    r = run_devkit("slugify", str(f))
    assert r.returncode == 0
    assert r.stdout == ""


# ---------------------------------------------------------------------------
# mdstats
# ---------------------------------------------------------------------------

MD_BASIC = (
    "# Title\n"
    "\n"
    "## Alpha\n"
    "Body text here.\n"
    "\n"
    "### Deep\n"
    "See [the docs](https://example.com) now.\n"
    "\n"
    "## Beta\n"
    "End.\n"
)
MD_BASIC_OUT = (
    "words: 16\n"
    "headings: 4\n"
    "links: 1\n"
    "Title\n"
    "  Alpha\n"
    "    Deep\n"
    "  Beta\n"
)


def test_mdstats_basic(tmp_path):
    f = write_file(tmp_path, "doc.md", MD_BASIC)
    r = run_devkit("mdstats", str(f))
    assert r.returncode == 0
    assert r.stdout == MD_BASIC_OUT


MD_EDGE = (
    "# Real Heading\n"
    "A bare https://example.com url and ![img](pic.png) and [ref][1].\n"
    "\n"
    "[1]: https://example.com\n"
    "\n"
    "Underlined\n"
    "=========\n"
    "Trailing text [one](a) [two](b).\n"
)
MD_EDGE_OUT = (
    "words: 19\n"
    "headings: 1\n"
    "links: 2\n"
    "Real Heading\n"
)


def test_mdstats_counting_rules(tmp_path):
    # Bare URLs, images, reference-style links and link definitions are not
    # links; setext headings are not headings; words are raw whitespace
    # tokens (markup included).
    f = write_file(tmp_path, "edge.md", MD_EDGE)
    r = run_devkit("mdstats", str(f))
    assert r.returncode == 0
    assert r.stdout == MD_EDGE_OUT


def test_mdstats_no_headings(tmp_path):
    f = write_file(tmp_path, "plain.md", "Just some text.\nNo headings here [x](y).\n")
    r = run_devkit("mdstats", str(f))
    assert r.returncode == 0
    assert r.stdout == "words: 7\nheadings: 0\nlinks: 1\n"


# ---------------------------------------------------------------------------
# diffsummary
# ---------------------------------------------------------------------------

DIFF_TWO_FILES = """\
diff --git a/src/zeta.py b/src/zeta.py
index 1111111..2222222 100644
--- a/src/zeta.py
+++ b/src/zeta.py
@@ -1,3 +1,4 @@
 line
-old
+new
+extra
 context
diff --git a/src/alpha.py b/src/alpha.py
index 3333333..4444444 100644
--- a/src/alpha.py
+++ b/src/alpha.py
@@ -10,2 +10,3 @@
 x
+a
+b
 y
"""
DIFF_TWO_FILES_OUT = "src/alpha.py: +2 -0\nsrc/zeta.py: +2 -1\ntotal: +4 -1 in 2 files\n"


def test_diffsummary_sorted_multi_file(tmp_path):
    f = write_file(tmp_path, "change.diff", DIFF_TWO_FILES)
    r = run_devkit("diffsummary", str(f))
    assert r.returncode == 0
    assert r.stdout == DIFF_TWO_FILES_OUT


DIFF_NEW_AND_DELETED = """\
diff --git a/newfile.txt b/newfile.txt
new file mode 100644
index 0000000..1111111
--- /dev/null
+++ b/newfile.txt
+one
+two
+three
diff --git a/old/gone.txt b/old/gone.txt
deleted file mode 100644
index 2222222..0000000
--- a/old/gone.txt
+++ /dev/null
@@ -1,2 +0,0 @@
-bye
-cya
"""
DIFF_NEW_AND_DELETED_OUT = "newfile.txt: +3 -0\nold/gone.txt: +0 -2\ntotal: +3 -2 in 2 files\n"


def test_diffsummary_new_and_deleted_files(tmp_path):
    f = write_file(tmp_path, "change.diff", DIFF_NEW_AND_DELETED)
    r = run_devkit("diffsummary", str(f))
    assert r.returncode == 0
    assert r.stdout == DIFF_NEW_AND_DELETED_OUT


DIFF_SINGLE = """\
diff --git a/only.py b/only.py
index 1111111..2222222 100644
--- a/only.py
+++ b/only.py
@@ -1 +1 @@
-a
+b
"""


def test_diffsummary_single_file_plural_literal(tmp_path):
    f = write_file(tmp_path, "one.diff", DIFF_SINGLE)
    r = run_devkit("diffsummary", str(f))
    assert r.returncode == 0
    assert r.stdout == "only.py: +1 -1\ntotal: +1 -1 in 1 files\n"


# ---------------------------------------------------------------------------
# csv2json / json2csv
# ---------------------------------------------------------------------------

CSV_IN = 'name,team,note\nAda,eng,"likes, commas"\nBob,design,simple\n'
JSON_OUT = (
    "[\n"
    "  {\n"
    '    "name": "Ada",\n'
    '    "team": "eng",\n'
    '    "note": "likes, commas"\n'
    "  },\n"
    "  {\n"
    '    "name": "Bob",\n'
    '    "team": "design",\n'
    '    "note": "simple"\n'
    "  }\n"
    "]\n"
)


def test_csv2json_basic(tmp_path):
    src = write_file(tmp_path, "in.csv", CSV_IN)
    out = tmp_path / "out.json"
    r = run_devkit("csv2json", str(src), str(out))
    assert r.returncode == 0
    assert r.stdout == ""
    assert out.read_text(encoding="utf-8") == JSON_OUT


def test_csv2json_header_only(tmp_path):
    src = write_file(tmp_path, "empty.csv", "a,b,c\n")
    out = tmp_path / "out.json"
    r = run_devkit("csv2json", str(src), str(out))
    assert r.returncode == 0
    assert out.read_text(encoding="utf-8") == "[]\n"


JSON_IN = '[{"name": "Ada", "team": "eng"}, {"name": "Bob", "note": "x,y"}]\n'
CSV_OUT = 'name,team,note\nAda,eng,\nBob,,"x,y"\n'


def test_json2csv_column_union_and_missing_keys(tmp_path):
    src = write_file(tmp_path, "in.json", JSON_IN)
    out = tmp_path / "out.csv"
    r = run_devkit("json2csv", str(src), str(out))
    assert r.returncode == 0
    assert r.stdout == ""
    assert out.read_text(encoding="utf-8") == CSV_OUT


def test_csv_json_roundtrip(tmp_path):
    original = "a,b\n1,2\n3,4\n"
    src = write_file(tmp_path, "in.csv", original)
    mid = tmp_path / "mid.json"
    back = tmp_path / "back.csv"
    r1 = run_devkit("csv2json", str(src), str(mid))
    assert r1.returncode == 0
    r2 = run_devkit("json2csv", str(mid), str(back))
    assert r2.returncode == 0
    assert back.read_text(encoding="utf-8") == original


# ---------------------------------------------------------------------------
# error handling
# ---------------------------------------------------------------------------


def test_missing_input_file_errors_cleanly(tmp_path):
    r = run_devkit("slugify", str(tmp_path / "does-not-exist.txt"))
    assert r.returncode != 0
    assert r.stdout == ""
    assert r.stderr.strip() != ""
    assert "Traceback" not in r.stderr
