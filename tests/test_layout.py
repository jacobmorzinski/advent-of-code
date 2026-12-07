from datetime import date

import pytest

from aoc.layout import (
    current_puzzle_year,
    day_dir,
    language_of,
    language_order,
    latest_day,
    list_versions,
    select_versions,
)


def mkdirs(base, *names):
    for n in names:
        (base / n).mkdir(parents=True)


def test_language_of():
    assert language_of("python") == "python"
    assert language_of("perl-regex") == "perl"


def test_current_puzzle_year():
    assert current_puzzle_year(date(2026, 12, 1)) == 2026
    assert current_puzzle_year(date(2026, 11, 30)) == 2025
    assert current_puzzle_year(date(2027, 3, 4)) == 2026


def test_day_dir_and_latest_day(tmp_path):
    assert day_dir(tmp_path, 2016, 3) == tmp_path / "2016" / "day_03"
    assert latest_day(tmp_path / "2016") == 0
    (tmp_path / "2016" / "day_03").mkdir(parents=True)
    (tmp_path / "2016" / "day_11").mkdir()
    (tmp_path / "2016" / "notes").mkdir()
    assert latest_day(tmp_path / "2016") == 11


def test_list_versions_skips_hidden(tmp_path):
    mkdirs(tmp_path, "python", "csharp-fast", ".vscode", "_scratch")
    (tmp_path / "input.txt").write_text("x")
    versions = list_versions(tmp_path)
    assert [v.name for v in versions] == ["csharp-fast", "python"]
    assert versions[0].language == "csharp"
    assert versions[0].path == tmp_path / "csharp-fast"


def test_select_single_version_is_default(tmp_path):
    mkdirs(tmp_path, "csharp")
    chosen = select_versions(tmp_path, preference=["python", "csharp"])
    assert [v.name for v in chosen] == ["csharp"]


def test_select_uses_day_default(tmp_path):
    mkdirs(tmp_path, "python", "python-alt")
    (tmp_path / "Taskfile.yml").write_text("version: '3'\nvars:\n  DEFAULT: python-alt\n")
    chosen = select_versions(tmp_path, preference=["python"])
    assert [v.name for v in chosen] == ["python-alt"]


def test_select_uses_preference(tmp_path):
    mkdirs(tmp_path, "csharp", "python")
    chosen = select_versions(tmp_path, preference=["python", "csharp"])
    assert [v.name for v in chosen] == ["python"]


def test_select_falls_back_to_first_by_name(tmp_path):
    mkdirs(tmp_path, "zig", "go")
    chosen = select_versions(tmp_path, preference=["python"])
    assert [v.name for v in chosen] == ["go"]


def test_select_lang_version_all(tmp_path):
    mkdirs(tmp_path, "python", "python-alt", "csharp")
    assert [v.name for v in select_versions(tmp_path, lang="python", preference=[])] == [
        "python",
        "python-alt",
    ]
    assert [v.name for v in select_versions(tmp_path, version="python-alt", preference=[])] == [
        "python-alt"
    ]
    assert len(select_versions(tmp_path, all_versions=True, preference=[])) == 3


def test_select_errors(tmp_path):
    with pytest.raises(LookupError, match="no versions"):
        select_versions(tmp_path, preference=[])
    mkdirs(tmp_path, "python")
    with pytest.raises(LookupError, match="no version named 'java'"):
        select_versions(tmp_path, version="java", preference=[])
    with pytest.raises(LookupError, match="no 'java' versions"):
        select_versions(tmp_path, lang="java", preference=[])


def test_language_order_reads_pyproject():
    assert language_order() == ["python", "csharp"]
