"""Convert between CSV and JSON (a list of flat objects keyed by CSV header)."""

import csv
import io
import json


def csv_to_json(in_path, out_path):
    """Read the CSV at *in_path* and write JSON to *out_path*.

    The JSON file contains exactly ``json.dumps(records, indent=2)`` plus one
    trailing newline; keys are in header order and all values are strings.
    """
    with open(in_path, newline="", encoding="utf-8") as f:
        records = [dict(row) for row in csv.DictReader(f)]
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(json.dumps(records, indent=2) + "\n")


def json_to_csv(in_path, out_path):
    """Read the JSON array at *in_path* and write CSV to *out_path*.

    Columns are the union of object keys in order of first appearance; a
    missing key yields an empty cell. Lines end with ``\\n``; an empty array
    produces an empty file.
    """
    with open(in_path, encoding="utf-8") as f:
        records = json.load(f)
    if not records:
        with open(out_path, "w", encoding="utf-8") as f:
            f.write("")
        return
    columns = []
    for record in records:
        for key in record:
            if key not in columns:
                columns.append(key)
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=columns, lineterminator="\n")
    writer.writeheader()
    for record in records:
        writer.writerow({key: record.get(key, "") for key in columns})
    with open(out_path, "w", encoding="utf-8", newline="") as f:
        f.write(buf.getvalue())
