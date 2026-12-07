import pytest

from aoc.cli import main


@pytest.fixture(autouse=True)
def use_fixtures(monkeypatch, fixtures_dir):
    monkeypatch.setenv("AOC_SOLUTIONS_DIR", str(fixtures_dir))


def test_run_all_day1(need_task, capsys):
    assert main(["run", "1", "--year", "2099", "--all"]) == 2  # python-crash is in there
    out = capsys.readouterr().out
    assert "python-wrong" in out and "wrong" in out


def test_run_single_version(need_task, capsys):
    assert main(["run", "1", "--year", "2099", "--version", "python"]) == 0
    assert "process" not in capsys.readouterr().out  # no table for a single version without --time


def test_run_time_prints_table(need_task, capsys):
    assert main(["run", "1", "--year", "2099", "--version", "python", "--time"]) == 0
    assert "process" in capsys.readouterr().out


def test_run_lang(need_task, capsys):
    assert main(["run", "1", "--year", "2099", "--lang", "python"]) == 2
    rows = [line.split()[0] for line in capsys.readouterr().out.splitlines() if line.startswith("python")]
    assert rows == ["python", "python-crash", "python-slow", "python-wrong"]


def test_unsupported_language_reported(need_task, capsys):
    assert main(["run", "2", "--year", "2099", "--all"]) == 2
    captured = capsys.readouterr()
    assert "no language support for 'perl'" in captured.out + captured.err
    python_row = next(line for line in captured.out.splitlines() if line.startswith("python"))
    assert "ok" in python_row


def test_list(capsys):
    assert main(["list", "--year", "2099"]) == 0
    assert "day_01: python, python-crash, python-slow, python-wrong" in capsys.readouterr().out


def test_missing_day(capsys):
    assert main(["run", "9", "--year", "2099"]) == 2
    assert "day_09" in capsys.readouterr().err


def test_validate_reports_bad_default(need_task, tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("AOC_SOLUTIONS_DIR", str(tmp_path))
    day = tmp_path / "2097" / "day_01"
    (day / "python").mkdir(parents=True)
    (day / "python-alt").mkdir()
    (day / "input.txt").write_text("1\n")
    (day / "Taskfile.yml").write_text("version: '3'\nvars:\n  DEFAULT: pyhton\n")
    assert main(["validate", "2097"]) == 2
    assert "DEFAULT 'pyhton'" in capsys.readouterr().out


def test_validate(need_task, capsys):
    # each day's default version is the plain `python` one, which is correct
    assert main(["validate", "2099"]) == 0
    out = capsys.readouterr().out
    assert "day_01" in out and "day_02" in out
