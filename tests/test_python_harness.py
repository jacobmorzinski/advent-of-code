import re

from aoc_harness import Solution, answer, run, slow


def setup_inputs(tmp_path, real="a\nb\nc\n", test="x\n"):
    (tmp_path / "input.txt").write_bytes(real.encode())
    (tmp_path / "input.test.txt").write_bytes(test.encode())
    return tmp_path / "input.txt"


def go(tmp_path, cls, *flags):
    inp = tmp_path / ("input.test.txt" if "--test" in flags else "input.txt")
    return run(cls, ["--input", str(inp), *flags])


class Good(Solution):
    @answer(3)
    def part_1(self):
        return len(self.lines)

    @answer("x")
    def part_2(self):
        return "x"


class Wrong(Solution):
    @answer(4)
    def part_1(self):
        return len(self.lines)


class StringAnswer(Solution):
    @answer(1234)
    def part_1(self):
        return "1234"


class OnlyPart1(Solution):
    def part_1(self):
        return 1


class Slow(Solution):
    @slow
    def part_1(self):
        return 1


class Debugging(Solution):
    def part_1(self):
        self.debug("hello")
        return 1


class Combined(Solution):
    @answer((1, 2))
    def solve(self):
        return 1, 2


class CombinedPartial(Solution):
    def solve(self):
        return 1, None


class Crash(Solution):
    def part_1(self):
        raise ValueError("boom")


def test_run_ok(tmp_path, capsys):
    setup_inputs(tmp_path)
    rc = go(tmp_path, Good)
    out, err = capsys.readouterr()
    assert rc == 0
    assert "== Part 1\n=== 3" in out
    assert "== Part 2\n=== x" in out
    assert re.search(r"^##aoc part=1 status=ok ms=\d+\.\d$", err, re.M)
    assert re.search(r"^##aoc part=2 status=ok ms=\d+\.\d$", err, re.M)


def test_wrong_answer(tmp_path, capsys):
    setup_inputs(tmp_path)
    rc = go(tmp_path, Wrong)
    _, err = capsys.readouterr()
    assert rc == 1
    assert "##aoc part=1 status=wrong" in err
    assert "got 3, expected 4" in err


def test_test_mode_skips_check(tmp_path, capsys):
    setup_inputs(tmp_path)
    rc = go(tmp_path, Wrong, "--test")
    _, err = capsys.readouterr()
    assert rc == 0
    assert "##aoc part=1 status=ok" in err


def test_answer_compares_as_string(tmp_path, capsys):
    setup_inputs(tmp_path)
    assert go(tmp_path, StringAnswer) == 0


def test_not_written(tmp_path, capsys):
    setup_inputs(tmp_path)
    rc = go(tmp_path, OnlyPart1)
    out, err = capsys.readouterr()
    assert rc == 0
    assert "== Part 2\n(not written yet)" in out
    assert "##aoc part=2 status=missing" in err


def test_slow(tmp_path, capsys):
    setup_inputs(tmp_path)
    assert go(tmp_path, Slow) == 0
    out, err = capsys.readouterr()
    assert "##aoc part=1 status=skipped" in err
    assert "(skipped slow part; rerun with --slow)" in out

    go(tmp_path, Slow, "--slow")
    assert "##aoc part=1 status=ok" in capsys.readouterr().err

    go(tmp_path, Slow, "--test")
    assert "##aoc part=1 status=ok" in capsys.readouterr().err


def test_debug_only_with_flag(tmp_path, capsys):
    setup_inputs(tmp_path)
    go(tmp_path, Debugging)
    assert "hello" not in capsys.readouterr().out
    go(tmp_path, Debugging, "--debug")
    assert "hello" in capsys.readouterr().out


def test_missing_input(tmp_path, capsys):
    rc = run(Good, ["--input", str(tmp_path / "nope.txt")])
    assert rc == 2
    assert "input file not found:" in capsys.readouterr().err


def test_empty_input(tmp_path, capsys):
    setup_inputs(tmp_path, real="\n\n")
    assert go(tmp_path, Good) == 2
    assert "input file is empty:" in capsys.readouterr().err


def test_crlf_input(tmp_path, capsys):
    setup_inputs(tmp_path, real="a\r\nb\r\n\r\n")
    seen = {}

    class Capture(Solution):
        def part_1(self):
            seen["input"] = self.input
            seen["lines"] = self.lines
            return 1

    go(tmp_path, Capture)
    assert seen["input"] == "a\nb"
    assert seen["lines"] == ["a", "b"]


class LinesSeen(Solution):
    seen: list = []

    def part_1(self):
        LinesSeen.seen = self.lines
        return 1


def test_utf8_bom_input(tmp_path, capsys):
    (tmp_path / "input.txt").write_bytes(b"\xef\xbb\xbf1\r\n2\r\n")
    assert go(tmp_path, LinesSeen) == 0
    assert LinesSeen.seen == ["1", "2"]


def test_utf16_input(tmp_path, capsys):
    (tmp_path / "input.txt").write_bytes("1\r\n2\r\n".encode("utf-16"))  # BOM + UTF-16LE, as PowerShell 5.1 writes
    assert go(tmp_path, LinesSeen) == 0
    assert LinesSeen.seen == ["1", "2"]


def test_undecodable_input(tmp_path, capsys):
    (tmp_path / "input.txt").write_bytes(b"\xff\x00\xc3\x28")
    assert go(tmp_path, LinesSeen) == 2
    assert "cannot decode input file" in capsys.readouterr().err


class ForgotReturn(Solution):
    @answer(42)
    def part_1(self):
        len(self.lines)


def test_declared_answer_with_no_value_is_wrong(tmp_path, capsys):
    setup_inputs(tmp_path)
    assert go(tmp_path, ForgotReturn) == 1
    err = capsys.readouterr().err
    assert "##aoc part=1 status=wrong" in err
    assert "got nothing, expected 42" in err


def test_declared_answer_with_no_value_in_test_mode_is_missing(tmp_path, capsys):
    setup_inputs(tmp_path)
    assert go(tmp_path, ForgotReturn, "--test") == 0
    assert "##aoc part=1 status=missing" in capsys.readouterr().err


def test_solve_combined(tmp_path, capsys):
    setup_inputs(tmp_path)
    assert go(tmp_path, Combined) == 0
    out, err = capsys.readouterr()
    assert "== Part 1\n=== 1" in out and "== Part 2\n=== 2" in out
    assert "##aoc part=1 status=ok" in err and "##aoc part=2 status=ok" in err


def test_solve_partial(tmp_path, capsys):
    setup_inputs(tmp_path)
    assert go(tmp_path, CombinedPartial) == 0
    assert "##aoc part=2 status=missing" in capsys.readouterr().err


def test_crash(tmp_path, capsys):
    setup_inputs(tmp_path)
    assert go(tmp_path, Crash) == 2
    assert "ValueError: boom" in capsys.readouterr().err


def test_default_input_path(tmp_path, capsys):
    setup_inputs(tmp_path, real="r1\nr2\n", test="t1\n")
    seen = []

    class Count(Solution):
        def part_1(self):
            seen.append(self.input)
            return 1

    solution_file = tmp_path / "python" / "solution.py"
    assert run(Count, [], solution_file=solution_file) == 0
    assert run(Count, ["--test"], solution_file=solution_file) == 0
    assert seen == ["r1\nr2", "t1"]
