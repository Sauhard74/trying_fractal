import pytest

from devkit.cli import main


def test_slugify_via_dispatcher(tmp_path, capsys):
    f = tmp_path / "lines.txt"
    f.write_text("Hello, World!\n", encoding="utf-8")
    assert main(["slugify", str(f)]) == 0
    assert capsys.readouterr().out == "hello-world\n"


def test_csv2json_via_dispatcher(tmp_path):
    src = tmp_path / "in.csv"
    src.write_text("a,b\n1,2\n", encoding="utf-8")
    out = tmp_path / "out.json"
    assert main(["csv2json", str(src), str(out)]) == 0
    assert out.read_text(encoding="utf-8") == '[\n  {\n    "a": "1",\n    "b": "2"\n  }\n]\n'


def test_missing_file_is_clean_error(tmp_path, capsys):
    assert main(["slugify", str(tmp_path / "nope.txt")]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.strip() != ""


def test_help_exits_zero():
    with pytest.raises(SystemExit) as excinfo:
        main(["--help"])
    assert excinfo.value.code == 0
