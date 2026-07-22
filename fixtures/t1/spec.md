# Task: Build `devkit` — a small developer-utilities CLI

Build a Python 3 package named `devkit` that provides a command-line tool with
the subcommands specified below. This document is the complete specification:
where a behavior is pinned down here, match it exactly; anything not mentioned
is yours to decide.

## Deliverables

1. A Python package named `devkit` (Python 3.9 or newer) in this repository.
2. `pip install -e .` run from the repository root must succeed and install a
   console script named `devkit`. The choice of build backend and project
   layout is yours.
3. Runtime dependencies: the Python standard library only. (Third-party
   development tools such as pytest are fine.)
4. Organize the implementation as one module per subcommand area (slugify,
   mdstats, diffsummary, csv↔json conversion), plus a CLI dispatcher that
   wires them together.
5. A pytest test suite in `tests/` with one test module per implementation
   module (e.g. `devkit/slugify.py` ↔ `tests/test_slugify.py`).
   `pytest` run from the repository root must pass.
6. A `README.md` documenting each subcommand: what it does, its arguments and
   flags, and at least one usage example.

## General behavior contract

- All file I/O is UTF-8 text. All output uses `\n` (LF) line endings.
- On success every subcommand exits with status 0.
- On any error — missing or unreadable input file, malformed input, bad
  arguments — print a message to stderr (and nothing to stdout) and exit
  with a non-zero status. Never dump a traceback for an expected error
  condition.
- Subcommands that write an output file print nothing to stdout on success.
- Every line printed to stdout is terminated by exactly one `\n`, including
  the last one.
- `devkit --help` and `devkit <subcommand> --help` print usage and exit 0
  (the exact help text is your choice).

## 1. `devkit slugify <file> [--inplace]`

Slugify each line of `<file>`. The slug of a line is computed as:

1. Lowercase the line (excluding its trailing newline).
2. Replace every run of one or more characters that are NOT ASCII lowercase
   letters or digits (`a-z`, `0-9`) with a single `-`.
3. Strip any leading or trailing `-` characters.

Examples:

| input line            | slug              |
|-----------------------|-------------------|
| `Hello, World!`       | `hello-world`     |
| `  Multiple   Spaces  ` | `multiple-spaces` |
| `Already-fine-123`    | `already-fine-123` |
| `!!!`                 | `` (empty)        |
| `Café Über`           | `caf-ber`         |

(Non-ASCII characters such as `é` or `ü` are not alphanumeric for this tool.)

Each input line produces exactly one output line — the slug, possibly empty —
terminated by `\n`. An empty input file produces empty output.

Without `--inplace`, print the result to stdout and leave `<file>` unchanged.
With `--inplace`, overwrite `<file>` with exactly what would have been
printed, and print nothing.

## 2. `devkit mdstats <file.md>`

Print statistics and a heading outline for a Markdown file. The output is
exactly three stat lines followed by the outline lines:

```
words: N
headings: N
links: N
<outline, one line per heading>
```

- **words** — the number of whitespace-separated tokens in the raw file
  content, literally `len(content.split())`. There is no Markdown awareness
  here: markup characters count as part of tokens.
- **headings** — the number of ATX headings. An ATX heading is a line that
  begins with 1–6 `#` characters followed by whitespace. The heading's text
  is the rest of the line with leading and trailing whitespace stripped
  (closing `#` characters are not treated specially). Setext (underlined)
  headings do not count.
- **links** — the number of inline links: occurrences of `[text](url)` where
  the `[` is not immediately preceded by `!` (images do not count). Bare
  URLs, reference-style links `[text][label]`, and link reference definitions
  do not count.
- **outline** — one line per heading, in file order: `2 * (level - 1)` spaces
  of indentation (H1 at column 0, H2 at 2, H3 at 4, …) followed by the
  heading text. Indentation uses the heading's absolute level, even if levels
  are skipped. There is no blank line between the stats and the outline. If
  there are no headings, there are no outline lines.

Example — for this input:

```markdown
# Title

## Alpha
Body text here.

### Deep
See [the docs](https://example.com) now.

## Beta
End.
```

the output is exactly:

```
words: 16
headings: 4
links: 1
Title
  Alpha
    Deep
  Beta
```

## 3. `devkit diffsummary <file.diff>`

Summarize a unified diff. The input is a sequence of per-file blocks; each
block contains `--- <old>` and `+++ <new>` header lines.

- A line counts as an **addition** if and only if it starts with `+` but not
  with `+++`.
- A line counts as a **deletion** if and only if it starts with `-` but not
  with `---`.
- A file's path comes from its `+++ ` header line; if that path is
  `/dev/null` (a deleted file), take the path from its `--- ` header line
  instead. Strip one leading `a/` or `b/` prefix if present.
- Sort the files by path in ascending lexicographic order (Python's default
  string ordering).

Output: one line per file, `path: +A -D`, then a final line
`total: +A -D in N files` where the totals are summed over all files and N is
the number of files. The word `files` is literal — it is used even when N is
1.

Example output:

```
src/alpha.py: +2 -0
src/zeta.py: +2 -1
total: +4 -1 in 2 files
```

## 4. `devkit csv2json <in.csv> <out.json>` and `devkit json2csv <in.json> <out.csv>`

Convert between CSV and JSON. The JSON form is a list of flat objects keyed
by the CSV header.

**csv2json**: read a CSV file whose first row is the header; write a JSON
array with one object per data row, keys in header order, all values strings
(no type inference). The output file contains exactly
`json.dumps(records, indent=2)` plus one trailing newline. A CSV with a
header row but no data rows produces `[]` (plus the trailing newline).

**json2csv**: read a JSON array of flat objects whose values are strings (as
produced by csv2json); write a CSV file with a header row. The columns are
the keys of the first object, in that object's order, followed by any keys
appearing for the first time in later objects, in order of first appearance.
A key missing from an object yields an empty cell in that row. Use standard
CSV quoting (quote a field only when it needs it) and `\n` line endings. An
empty JSON array produces an empty output file.

Both subcommands print nothing to stdout on success.

Example — for `in.csv`:

```
name,team,note
Ada,eng,"likes, commas"
Bob,design,simple
```

`devkit csv2json in.csv out.json` writes exactly:

```json
[
  {
    "name": "Ada",
    "team": "eng",
    "note": "likes, commas"
  },
  {
    "name": "Bob",
    "team": "design",
    "note": "simple"
  }
]
```

(followed by one trailing newline).
