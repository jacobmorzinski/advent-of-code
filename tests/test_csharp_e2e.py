import shutil

import pytest

from aoc.launch import run_version
from aoc.layout import Version, languages_dir

HARNESS = languages_dir() / "csharp" / "AoC.Harness" / "AoC.Harness.csproj"
TEMPLATE_PROJECT_LINE = "#:project ../../../../languages/csharp/AoC.Harness/AoC.Harness.csproj"


@pytest.fixture(autouse=True)
def need_dotnet(need_task):
    if shutil.which("dotnet") is None:
        pytest.skip("dotnet is not on PATH")


@pytest.fixture
def day3(fixtures_dir):
    return fixtures_dir / "2099" / "day_03"


def go(day, name, *flags):
    inp = day / ("input.test.txt" if "--test" in flags else "input.txt")
    v = Version(name, "csharp", day / name)
    return run_version(v, inp, list(flags), languages=languages_dir())


def statuses(outcome):
    return [p.status for p in outcome.parts]


def test_csharp_ok(day3):
    # input.txt has CRLF line endings; Part2 only matches if they were normalized
    o = go(day3, "csharp")
    assert o.exit_code == 0
    assert statuses(o) == ["ok", "ok"]
    assert all(p.ms is not None for p in o.parts)


def test_csharp_wrong(day3, capsys):
    o = go(day3, "csharp-wrong")
    assert o.exit_code == 1
    assert o.parts[0].status == "wrong"
    assert "got 3, expected 4" in capsys.readouterr().err


def test_csharp_crash(day3, capsys):
    o = go(day3, "csharp-crash")
    assert o.exit_code == 2
    assert "InvalidOperationException" in capsys.readouterr().err


def test_csharp_slow(day3):
    assert go(day3, "csharp-slow").parts[1].status == "skipped"
    assert go(day3, "csharp-slow", "--slow").parts[1].status == "ok"


def test_csharp_test_mode(day3):
    assert go(day3, "csharp", "--test").exit_code == 0


def test_csharp_solve(day3):
    o = go(day3, "csharp-solve")
    assert o.exit_code == 0
    assert statuses(o) == ["ok", "ok"]


def test_csharp_not_written(tmp_path):
    # the template's #:project path only works under solutions/, so point it at the harness directly
    day = tmp_path / "day_04"
    (day / "csharp").mkdir(parents=True)
    (day / "input.txt").write_text("1\n")
    template = (languages_dir() / "csharp" / "template" / "solution.cs").read_text()
    assert TEMPLATE_PROJECT_LINE in template
    (day / "csharp" / "solution.cs").write_text(
        template.replace(TEMPLATE_PROJECT_LINE, f"#:project {HARNESS.as_posix()}")
    )
    o = go(day, "csharp")
    assert o.exit_code == 0
    assert statuses(o) == ["missing", "missing"]


def test_csharp_declared_answer_with_null_is_wrong(day3, capsys):
    o = go(day3, "csharp-null")
    assert o.exit_code == 1
    assert o.parts[0].status == "wrong"
    assert "got nothing, expected 42" in capsys.readouterr().err


def test_csharp_constructor_crash(day3, capsys):
    o = go(day3, "csharp-ctor")
    assert o.exit_code == 2
    assert "FormatException" in capsys.readouterr().err


def test_csharp_utf16_input(tmp_path):
    day = tmp_path / "day_09"
    (day / "csharp").mkdir(parents=True)
    (day / "input.txt").write_bytes("a\r\nb\r\nc\r\n".encode("utf-16"))
    source = (day3_dir() / "csharp" / "solution.cs").read_text()
    (day / "csharp" / "solution.cs").write_text(
        source.replace("../../../../../../languages/csharp/AoC.Harness/AoC.Harness.csproj", HARNESS.as_posix())
    )
    o = go(day, "csharp")
    assert o.exit_code == 0
    assert statuses(o) == ["ok", "ok"]


def day3_dir():
    from conftest import FIXTURES

    return FIXTURES / "2099" / "day_03"


def test_csharp_profile(day3):
    if shutil.which("dotnet-trace") is None:
        pytest.skip("dotnet-trace is not installed")
    trace = day3 / "csharp" / "profile.nettrace"
    try:
        v = Version("csharp", "csharp", day3 / "csharp")
        o = run_version(v, day3 / "input.txt", [], languages=languages_dir(), task_name="profile")
        assert o.exit_code == 0
        assert [p.status for p in o.parts] == ["ok", "ok"]
        assert trace.is_file() and trace.stat().st_size > 0
    finally:
        trace.unlink(missing_ok=True)


def test_csharp_build_failure(day3, capsys):
    o = go(day3, "csharp-broken")
    assert o.exit_code == 2
    assert o.note == "build failed"
    assert "error" in capsys.readouterr().err.lower()
