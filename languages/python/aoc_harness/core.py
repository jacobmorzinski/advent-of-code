"""Python harness: reads input, runs parts, checks declared answers, reports results.

Contract with the `aoc` runner (see README):
  args    --input PATH  --test  --debug  --slow
  stdout  "== Part N" / "=== <answer>"
  stderr  "##aoc part=N status=ok|wrong|skipped|missing[ ms=X.X]"
  exit    0 ok/skipped/missing/test, 1 wrong answer, 2 crash or bad input
"""

import argparse
import functools
import inspect
import sys
import traceback
from pathlib import Path
from time import perf_counter
from typing import Any

_SKIPPED = object()
_NOT_WRITTEN = object()


class Solution:
    def __init__(self, input_text: str, *, use_test_data=False, is_debugging=False, run_slow=False):
        self.input = input_text
        self.use_test_data = use_test_data
        self.is_debugging = is_debugging
        self.run_slow = run_slow

    @property
    def lines(self) -> list[str]:
        return self.input.split("\n")

    def debug(self, *objects: Any) -> None:
        if self.is_debugging:
            print(*objects)

    def part_1(self):
        raise NotImplementedError

    def part_2(self):
        raise NotImplementedError

    def solve(self) -> tuple:
        """Override instead of part_1/part_2 when one computation yields both answers."""
        raise NotImplementedError


def answer(expected):
    """Declare the expected answer (a 2-tuple when decorating `solve`)."""

    def deco(func):
        func._aoc_answer = expected
        return func

    return deco


def slow(func):
    """Skip this part unless --slow (or --test) is given."""

    @functools.wraps(func)
    def wrapper(self):
        if self.run_slow or self.use_test_data:
            return func(self)
        return _SKIPPED

    return wrapper


def _parse_args(argv):
    parser = argparse.ArgumentParser(description="Run an Advent of Code solution")
    parser.add_argument("--input", help="input file (default: ../input.txt next to the solution)")
    parser.add_argument("--test", action="store_true", help="use example input; don't check answers")
    parser.add_argument("--debug", action="store_true", help="show debug() output")
    parser.add_argument("--slow", action="store_true", help="run parts marked slow")
    return parser.parse_args(argv)


def _read_input(path: Path) -> str | None:
    if not path.is_file():
        _err(f"input file not found: {path}")
        return None
    data = path.read_bytes()
    # Windows editors and PowerShell write UTF-8 with a BOM, or UTF-16
    encoding = "utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
    try:
        text = data.decode(encoding)
    except UnicodeDecodeError:
        _err(f"cannot decode input file (expected UTF-8 or UTF-16): {path}")
        return None
    text = text.replace("\r\n", "\n").rstrip("\n")
    if not text:
        _err(f"input file is empty: {path}")
        return None
    return text


def _err(message: str) -> None:
    sys.stdout.flush()
    print(message, file=sys.stderr, flush=True)


def _timed(call):
    start = perf_counter()
    try:
        value = call()
    except NotImplementedError:
        value = _NOT_WRITTEN
    return value, (perf_counter() - start) * 1000


def _report(part: int, value, expected, ms: float, check: bool) -> int:
    print(f"== Part {part}")
    if value is _SKIPPED:
        print("(skipped slow part; rerun with --slow)\n")
        _err(f"##aoc part={part} status=skipped")
        return 0
    if value is None and check and expected is not None:
        # an answer is declared, so returning nothing is a regression, not an unwritten part
        print("=== None\n")
        _err(f"Part {part}: wrong answer: got nothing, expected {expected}")
        _err(f"##aoc part={part} status=wrong ms={ms:.1f}")
        return 1
    if value is None or value is _NOT_WRITTEN:
        print("(not written yet)\n")
        _err(f"##aoc part={part} status=missing")
        return 0
    print(f"=== {value}\n")
    if check and expected is not None and str(value) != str(expected):
        _err(f"Part {part}: wrong answer: got {value}, expected {expected}")
        _err(f"##aoc part={part} status=wrong ms={ms:.1f}")
        return 1
    _err(f"##aoc part={part} status=ok ms={ms:.1f}")
    return 0


def run(cls: type[Solution], argv: list[str] | None = None, solution_file: Path | None = None) -> int:
    args = _parse_args(argv)
    if args.input:
        path = Path(args.input)
    else:
        here = Path(solution_file or inspect.getfile(cls)).resolve().parent
        path = here.parent / ("input.test.txt" if args.test else "input.txt")

    text = _read_input(path)
    if text is None:
        return 2

    solution = cls(text, use_test_data=args.test, is_debugging=args.debug, run_slow=args.slow)
    check = not args.test
    try:
        if type(solution).solve is not Solution.solve:
            expected = getattr(type(solution).solve, "_aoc_answer", None) or (None, None)
            value, ms = _timed(solution.solve)
            if value is _SKIPPED or value is _NOT_WRITTEN or value is None:
                values = (value, value)
            else:
                values = tuple(value)
            # the combined time is reported on part 1 so totals don't double count
            codes = [
                _report(1, values[0], expected[0], ms, check),
                _report(2, values[1], expected[1], 0.0, check),
            ]
        else:
            codes = []
            for part in (1, 2):
                method = getattr(solution, f"part_{part}")
                value, ms = _timed(method)
                codes.append(_report(part, value, getattr(method, "_aoc_answer", None), ms, check))
    except Exception:
        _err(traceback.format_exc().rstrip())
        return 2
    return max(codes)
