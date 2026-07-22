import json

from devkit.csvjson import csv_to_json, json_to_csv

CSV_IN = 'name,team,note\nAda,eng,"likes, commas"\nBob,design,simple\n'


def test_csv_to_json_exact_bytes(tmp_path):
    src = tmp_path / "in.csv"
    src.write_text(CSV_IN, encoding="utf-8")
    out = tmp_path / "out.json"
    csv_to_json(str(src), str(out))
    records = json.loads(out.read_text(encoding="utf-8"))
    assert records == [
        {"name": "Ada", "team": "eng", "note": "likes, commas"},
        {"name": "Bob", "team": "design", "note": "simple"},
    ]
    assert out.read_text(encoding="utf-8").endswith("}\n]\n")


def test_csv_to_json_header_only(tmp_path):
    src = tmp_path / "in.csv"
    src.write_text("a,b,c\n", encoding="utf-8")
    out = tmp_path / "out.json"
    csv_to_json(str(src), str(out))
    assert out.read_text(encoding="utf-8") == "[]\n"


def test_json_to_csv_column_union(tmp_path):
    src = tmp_path / "in.json"
    src.write_text(
        '[{"name": "Ada", "team": "eng"}, {"name": "Bob", "note": "x,y"}]\n',
        encoding="utf-8",
    )
    out = tmp_path / "out.csv"
    json_to_csv(str(src), str(out))
    assert out.read_text(encoding="utf-8") == (
        'name,team,note\nAda,eng,\nBob,,"x,y"\n'
    )


def test_json_to_csv_empty_array(tmp_path):
    src = tmp_path / "in.json"
    src.write_text("[]\n", encoding="utf-8")
    out = tmp_path / "out.csv"
    json_to_csv(str(src), str(out))
    assert out.read_text(encoding="utf-8") == ""


def test_roundtrip(tmp_path):
    original = "a,b\n1,2\n3,4\n"
    src = tmp_path / "in.csv"
    src.write_text(original, encoding="utf-8")
    mid = tmp_path / "mid.json"
    back = tmp_path / "back.csv"
    csv_to_json(str(src), str(mid))
    json_to_csv(str(mid), str(back))
    assert back.read_text(encoding="utf-8") == original
