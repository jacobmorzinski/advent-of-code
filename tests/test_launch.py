import shutil

import pytest

from aoc.launch import UnsupportedLanguage, run_version, taskfile_for
from aoc.layout import Version, languages_dir


def version(day, name):
    return Version(name, name.split("-")[0], day / name)


@pytest.fixture
def day1(fixtures_dir):
    return fixtures_dir / "2099" / "day_01"


def go(day, name, *flags, task_name="run"):
    inp = day / ("input.test.txt" if "--test" in flags else "input.txt")
    return run_version(version(day, name), inp, list(flags), languages=languages_dir(), task_name=task_name)


def test_run_version_ok(need_task, day1):
    o = go(day1, "python")
    assert o.exit_code == 0
    assert [p.status for p in o.parts] == ["ok", "ok"]
    assert o.process_ms > 0


def test_run_version_wrong(need_task, day1):
    o = go(day1, "python-wrong")
    assert o.exit_code == 1
    assert o.parts[0].status == "wrong"


def test_run_version_crash(need_task, day1, capsys):
    o = go(day1, "python-crash")
    assert o.exit_code == 2
    assert "Traceback" in capsys.readouterr().err


def test_run_version_slow_flag(need_task, day1):
    assert go(day1, "python-slow").parts[1].status == "skipped"
    assert go(day1, "python-slow", "--slow").parts[1].status == "ok"


def test_run_version_test_input(need_task, day1):
    # declared answers are for the real input; test mode must not check them
    o = go(day1, "python", "--test")
    assert o.exit_code == 0


def test_run_version_path_with_spaces(need_task, day1, tmp_path):
    day = tmp_path / "has space" / "day_01"
    shutil.copytree(day1, day)
    assert go(day, "python").exit_code == 0


def test_crash_outside_a_part_is_error(need_task, tmp_path):
    # a syntax error kills Python before the harness runs (raw exit 1, no result lines)
    day = tmp_path / "day_01"
    (day / "python-syntax").mkdir(parents=True)
    (day / "input.txt").write_text("1\n")
    (day / "python-syntax" / "solution.py").write_text("def (:\n")
    o = go(day, "python-syntax")
    assert o.exit_code == 2
    assert o.parts == []


def test_profile_wrong_answer_exits_1(need_task, day1):
    # cProfile swallows SystemExit, so the exit code must come from the result lines
    o = go(day1, "python-wrong", task_name="profile")
    assert o.exit_code == 1
    assert o.parts[0].status == "wrong"


def test_taskfile_for_unsupported(tmp_path):
    (tmp_path / "perl").mkdir()
    with pytest.raises(UnsupportedLanguage, match="no language support for 'perl'"):
        taskfile_for(version(tmp_path, "perl"), languages_dir())


def test_version_taskfile_override(tmp_path):
    (tmp_path / "python").mkdir()
    (tmp_path / "python" / "Taskfile.yml").write_text("version: '3'\n")
    assert taskfile_for(version(tmp_path, "python"), languages_dir()) == tmp_path / "python" / "Taskfile.yml"


def test_taskfile_for_language_default(tmp_path):
    (tmp_path / "python").mkdir()
    assert taskfile_for(version(tmp_path, "python"), languages_dir()) == languages_dir() / "python" / "Taskfile.yml"
