"""`aoc` command line: run, list, validate (and start, see scaffold.py)."""

import argparse
import sys
from dataclasses import replace
from datetime import date
from pathlib import Path

from aoc.launch import RunOutcome, UnsupportedLanguage, run_version
from aoc.layout import (
    DAY_RE,
    Version,
    current_puzzle_year,
    day_dir,
    language_order,
    languages_dir,
    latest_day,
    list_versions,
    select_versions,
    solutions_dir,
)
from aoc.report import format_summary
from aoc.scaffold import start


def _err(message: str) -> None:
    sys.stdout.flush()
    print(message, file=sys.stderr, flush=True)


def _day_folders(year_dir: Path) -> list[Path]:
    if not year_dir.is_dir():
        return []
    return sorted(p for p in year_dir.iterdir() if p.is_dir() and DAY_RE.match(p.name))


def _run_one(version: Version, input_path: Path, flags: list[str], task_name: str) -> RunOutcome:
    try:
        return run_version(version, input_path, flags, languages=languages_dir(), task_name=task_name)
    except UnsupportedLanguage as e:
        _err(str(e))
        return RunOutcome(version, 2, 0.0, note="unsupported")


def cmd_run(args) -> int:
    year_dir = solutions_dir() / str(args.year)
    day = args.day or latest_day(year_dir)
    if not 1 <= day <= 25:
        _err(f"no day to run in {year_dir} (day must be 1-25)" if day == 0 else f"day {day} is not in 1-25")
        return 2
    folder = day_dir(solutions_dir(), args.year, day)
    if not folder.is_dir():
        _err(f"no such day folder: {folder}")
        return 2
    try:
        versions = select_versions(
            folder, version=args.version, lang=args.lang, all_versions=args.all, preference=language_order()
        )
    except LookupError as e:
        _err(str(e))
        return 2

    input_path = folder / ("input.test.txt" if args.test else "input.txt")
    flags = [f for f, on in (("--test", args.test), ("--debug", args.debug), ("--slow", args.slow)) if on]
    task_name = "profile" if args.profile else "run"

    outcomes = []
    for v in versions:
        if len(versions) > 1:
            print(f"\n##### {v.name}", flush=True)
        outcomes.append(_run_one(v, input_path, flags, task_name))

    if args.time or len(outcomes) > 1:
        print("\n" + format_summary(outcomes))
    return max(o.exit_code for o in outcomes)


def cmd_list(args) -> int:
    for folder in _day_folders(solutions_dir() / str(args.year)):
        print(f"{folder.name}: {', '.join(v.name for v in list_versions(folder))}")
    return 0


def cmd_validate(args) -> int:
    outcomes = []
    flags = ["--slow"] if args.slow else []
    for folder in _day_folders(solutions_dir() / str(args.year)):
        label = Version(folder.name, "", folder)
        if not (folder / "input.txt").is_file():
            outcomes.append(RunOutcome(label, 0, 0.0, note="no input"))
            continue
        if not list_versions(folder):
            outcomes.append(RunOutcome(label, 0, 0.0, note="no versions"))
            continue
        try:
            (v,) = select_versions(folder, preference=language_order())
        except LookupError as e:  # e.g. a mistyped DEFAULT: that's a failure, not a skip
            outcomes.append(RunOutcome(label, 2, 0.0, note=str(e)))
            continue
        print(f"\n##### {folder.name} {v.name}", flush=True)
        outcome = _run_one(v, folder / "input.txt", flags, "run")
        outcomes.append(replace(outcome, version=replace(v, name=f"{folder.name} {v.name}")))
    print("\n" + format_summary(outcomes))
    return max((o.exit_code for o in outcomes), default=0)


def cmd_start(args) -> int:
    lang = args.lang or language_order()[0]
    try:
        created = start(solutions_dir(), languages_dir(), args.year, args.day, lang, args.as_name)
    except (ValueError, FileExistsError) as e:
        _err(str(e))
        return 2
    for path in created:
        print(f"created {path}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    this_year = current_puzzle_year(date.today())
    parser = argparse.ArgumentParser(prog="aoc", description="Run Advent of Code solutions in any language")
    sub = parser.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", help="run a day's solution(s)")
    run.add_argument("day", nargs="?", type=int, help="day 1-25 (default: latest day folder)")
    run.add_argument("--year", type=int, default=this_year)
    pick = run.add_mutually_exclusive_group()
    pick.add_argument("--lang", help="run every version in this language")
    pick.add_argument("--version", help="run this version folder (e.g. perl-regex)")
    pick.add_argument("--all", action="store_true", help="run every version")
    run.add_argument("--test", action="store_true", help="use input.test.txt; don't check answers")
    run.add_argument("--debug", action="store_true", help="show debug output")
    run.add_argument("--slow", action="store_true", help="run parts marked slow")
    run.add_argument("--time", action="store_true", help="print the timing table")
    run.add_argument("--profile", action="store_true", help="run under the language's profiler")
    run.set_defaults(func=cmd_run)

    st = sub.add_parser("start", help="start a day, or add a language version to one")
    st.add_argument("day", nargs="?", type=int, help="day 1-25 (default: the day after the latest)")
    st.add_argument("--year", type=int, default=this_year)
    st.add_argument("--lang", help="language (default: first in [tool.aoc].language_order)")
    st.add_argument("--as", dest="as_name", help="version folder name, e.g. python-fast")
    st.set_defaults(func=cmd_start)

    lst = sub.add_parser("list", help="list days and their versions")
    lst.add_argument("--year", type=int, default=this_year)
    lst.set_defaults(func=cmd_list)

    val = sub.add_parser("validate", help="run every day's default version on its real input")
    val.add_argument("year", type=int)
    val.add_argument("--slow", action="store_true", help="run parts marked slow")
    val.set_defaults(func=cmd_validate)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except RuntimeError as e:  # e.g. Task not installed
        _err(str(e))
        return 2
