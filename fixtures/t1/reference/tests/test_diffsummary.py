from devkit.diffsummary import format_summary, summarize

DIFF = """\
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
new file mode 100644
index 0000000..3333333
--- /dev/null
+++ b/src/alpha.py
+x
"""


def test_summarize_counts_and_sorts():
    per_file, adds, dels = summarize(DIFF)
    assert per_file == [("src/alpha.py", 1, 0), ("src/zeta.py", 2, 1)]
    assert (adds, dels) == (3, 1)


def test_format_summary():
    assert format_summary(*summarize(DIFF)) == (
        "src/alpha.py: +1 -0\n"
        "src/zeta.py: +2 -1\n"
        "total: +3 -1 in 2 files\n"
    )


def test_deleted_file_uses_old_path():
    diff = "--- a/gone.txt\n+++ /dev/null\n-bye\n"
    per_file, adds, dels = summarize(diff)
    assert per_file == [("gone.txt", 0, 1)]
    assert (adds, dels) == (0, 1)


def test_plural_is_literal_for_one_file():
    diff = "--- a/only.py\n+++ b/only.py\n@@ -1 +1 @@\n-a\n+b\n"
    assert format_summary(*summarize(diff)) == (
        "only.py: +1 -1\ntotal: +1 -1 in 1 files\n"
    )
