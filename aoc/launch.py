"""Launch one version of a day through its language Taskfile."""

import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from time import perf_counter

from aoc.layout import Version
from aoc.results import PartResult, parse_result_lines

# Task's own failure line ("task: Failed to run task ...") adds nothing to the solution's output
TASK_NOISE = "task: Failed to run task"


class UnsupportedLanguage(Exception):
    pass


@dataclass
class RunOutcome:
    version: Version
    exit_code: int
    process_ms: float
    parts: list[PartResult] = field(default_factory=list)
    note: str = ""


def find_task() -> str:
    task = shutil.which("task")
    if task is None:
        raise RuntimeError("Task not found on PATH; see README setup")
    return task


def taskfile_for(version: Version, languages: Path) -> Path:
    own = version.path / "Taskfile.yml"
    if own.is_file():
        return own
    shared = languages / version.language / "Taskfile.yml"
    if shared.is_file():
        return shared
    lang = version.language
    raise UnsupportedLanguage(f"no language support for '{lang}' (expected languages/{lang}/Taskfile.yml)")


def _clean(stderr: str) -> str:
    return "".join(line for line in stderr.splitlines(keepends=True) if not line.startswith(TASK_NOISE))


def run_version(
    version: Version,
    input_path: Path,
    flags: list[str],
    *,
    languages: Path,
    task_name: str = "run",
) -> RunOutcome:
    taskfile = taskfile_for(version, languages)
    base = [
        find_task(),
        "--exit-code",
        "--taskfile",
        taskfile.as_posix(),
    ]
    variables = [f"SRC={version.path.resolve().as_posix()}", f"INPUT={input_path.resolve().as_posix()}"]

    build = subprocess.run(
        [*base, "build", *variables],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if build.returncode != 0:
        sys.stderr.write(build.stdout + _clean(build.stderr))
        return RunOutcome(version, 2, 0.0, note="build failed")

    sys.stdout.flush()
    start = perf_counter()
    proc = subprocess.run(
        [*base, task_name, *variables, f"ARGS={' '.join(flags)}"],
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    process_ms = (perf_counter() - start) * 1000

    parts, rest = parse_result_lines(proc.stderr)
    rest = _clean(rest)
    if rest:
        sys.stderr.write(rest)
        sys.stderr.flush()
    return RunOutcome(version, proc.returncode, process_ms, parts)
