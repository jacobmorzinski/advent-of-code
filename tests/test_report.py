from pathlib import Path

from aoc.launch import RunOutcome
from aoc.layout import Version
from aoc.report import format_summary
from aoc.results import PartResult


def v(name):
    return Version(name, name.split("-")[0], Path(name))


def test_format_summary():
    outcomes = [
        RunOutcome(v("python"), 0, 210.0, [PartResult(1, "ok", 10.0), PartResult(2, "ok", 2.5)]),
        RunOutcome(v("csharp-x"), 2, 0.0, note="build failed"),
        RunOutcome(v("python-slow"), 0, 1500.0, [PartResult(1, "ok", 1.0), PartResult(2, "skipped", None)]),
        RunOutcome(v("python-crash"), 2, 90.0, []),
    ]
    s = format_summary(outcomes)
    lines = s.splitlines()
    assert "process" in lines[0]
    assert "python" in s and "12.5 ms" in s and "210.0 ms" in s
    assert "build failed" in s
    assert "1.50 s" in s and "skipped" in s
    crash = next(line for line in lines if line.startswith("python-crash"))
    assert "error" in crash
