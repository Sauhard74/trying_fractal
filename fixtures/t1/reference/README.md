# devkit

A small developer-utilities CLI. Python 3.9+, standard library only.

## Install

```
pip install -e .
```

## Subcommands

### `devkit slugify <file> [--inplace]`

Slugify each line of `<file>`: lowercase it, replace every run of characters
that are not ASCII `a-z`/`0-9` with a single `-`, and strip leading/trailing
`-`. Prints the result to stdout, or rewrites the file with `--inplace`.

```
$ printf 'Hello, World!\n' > lines.txt
$ devkit slugify lines.txt
hello-world
```

### `devkit mdstats <file.md>`

Print `words: N`, `headings: N`, `links: N` (whitespace tokens, ATX headings,
inline `[text](url)` links) followed by the heading outline indented two
spaces per level.

```
$ devkit mdstats README.md
words: 42
headings: 3
links: 1
devkit
  Install
  Subcommands
```

### `devkit diffsummary <file.diff>`

Print `path: +A -D` per changed file (sorted by path), then
`total: +A -D in N files`.

```
$ devkit diffsummary change.diff
src/alpha.py: +2 -0
total: +2 -0 in 1 files
```

### `devkit csv2json <in.csv> <out.json>` / `devkit json2csv <in.json> <out.csv>`

Convert between CSV and a JSON array of flat objects keyed by the CSV header.
JSON is written with `json.dumps(records, indent=2)` plus a trailing newline;
CSV uses `\n` line endings and minimal quoting.

```
$ devkit csv2json people.csv people.json
$ devkit json2csv people.json roundtrip.csv
```

## Development

```
pytest
```
