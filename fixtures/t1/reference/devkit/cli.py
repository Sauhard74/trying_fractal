"""Command-line dispatcher for the devkit subcommands."""

import argparse
import sys

from . import csvjson, diffsummary, mdstats, slugify


def _read_text(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def _cmd_slugify(args):
    text = _read_text(args.file)
    result = slugify.slugify_text(text)
    if args.inplace:
        with open(args.file, "w", encoding="utf-8") as f:
            f.write(result)
    else:
        sys.stdout.write(result)


def _cmd_mdstats(args):
    words, headings, links = mdstats.analyze(_read_text(args.file))
    sys.stdout.write(mdstats.format_stats(words, headings, links))


def _cmd_diffsummary(args):
    per_file, adds, dels = diffsummary.summarize(_read_text(args.file))
    sys.stdout.write(diffsummary.format_summary(per_file, adds, dels))


def _cmd_csv2json(args):
    csvjson.csv_to_json(args.in_csv, args.out_json)


def _cmd_json2csv(args):
    csvjson.json_to_csv(args.in_json, args.out_csv)


def build_parser():
    parser = argparse.ArgumentParser(
        prog="devkit", description="A small developer-utilities CLI."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("slugify", help="slugify each line of a file")
    p.add_argument("file")
    p.add_argument(
        "--inplace", action="store_true", help="rewrite the file in place"
    )
    p.set_defaults(func=_cmd_slugify)

    p = sub.add_parser("mdstats", help="Markdown statistics and heading outline")
    p.add_argument("file")
    p.set_defaults(func=_cmd_mdstats)

    p = sub.add_parser("diffsummary", help="summarize a unified diff")
    p.add_argument("file")
    p.set_defaults(func=_cmd_diffsummary)

    p = sub.add_parser("csv2json", help="convert CSV to JSON")
    p.add_argument("in_csv")
    p.add_argument("out_json")
    p.set_defaults(func=_cmd_csv2json)

    p = sub.add_parser("json2csv", help="convert JSON to CSV")
    p.add_argument("in_json")
    p.add_argument("out_csv")
    p.set_defaults(func=_cmd_json2csv)

    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        args.func(args)
    except (OSError, ValueError) as exc:
        print(f"devkit: error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
