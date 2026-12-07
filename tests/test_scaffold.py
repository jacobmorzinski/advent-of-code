import pytest

from aoc.cli import main
from aoc.layout import languages_dir
from aoc.scaffold import start

needs_csharp_template = pytest.mark.skipif(
    not (languages_dir() / "csharp" / "template").is_dir(), reason="csharp template not built yet"
)


def test_start_creates_day_and_python(tmp_path):
    made = start(tmp_path, languages_dir(), 2016, 4, "python")
    d = tmp_path / "2016" / "day_04"
    assert (d / "input.txt").exists() and (d / "input.test.txt").exists()
    text = (d / "python" / "solution.py").read_text()
    assert "adventofcode.com/2016/day/4" in text and "{year}" not in text
    assert d / "python" / "solution.py" in made


@needs_csharp_template
def test_start_second_language_keeps_inputs(tmp_path):
    start(tmp_path, languages_dir(), 2016, 4, "python")
    d = tmp_path / "2016" / "day_04"
    (d / "input.txt").write_text("data")
    start(tmp_path, languages_dir(), 2016, 4, "csharp")
    assert (d / "input.txt").read_text() == "data"
    assert (d / "csharp" / "solution.cs").exists()


def test_start_named_variant(tmp_path):
    start(tmp_path, languages_dir(), 2016, 4, "python", "python-fast")
    assert (tmp_path / "2016" / "day_04" / "python-fast" / "solution.py").exists()


def test_start_rejects_mismatched_name(tmp_path):
    with pytest.raises(ValueError, match="python-fast"):
        start(tmp_path, languages_dir(), 2016, 4, "csharp", "python-fast")


def test_start_existing_version(tmp_path):
    start(tmp_path, languages_dir(), 2016, 4, "python")
    with pytest.raises(FileExistsError):
        start(tmp_path, languages_dir(), 2016, 4, "python")


def test_start_next_day(tmp_path):
    (tmp_path / "2016" / "day_02").mkdir(parents=True)
    start(tmp_path, languages_dir(), 2016, None, "python")
    assert (tmp_path / "2016" / "day_03" / "python" / "solution.py").exists()


def test_start_unknown_language(tmp_path):
    with pytest.raises(ValueError, match="languages/cobol/template"):
        start(tmp_path, languages_dir(), 2016, 4, "cobol")


def test_start_day_out_of_range(tmp_path):
    with pytest.raises(ValueError, match="1-25"):
        start(tmp_path, languages_dir(), 2016, 26, "python")


def test_start_cli(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("AOC_SOLUTIONS_DIR", str(tmp_path))
    assert main(["start", "7", "--year", "2016", "--lang", "python"]) == 0
    assert "solution.py" in capsys.readouterr().out
    assert main(["start", "7", "--year", "2016", "--lang", "python"]) == 2
    assert "already exists" in capsys.readouterr().err
