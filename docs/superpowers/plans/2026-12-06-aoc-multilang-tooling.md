# Multi-language AoC Tooling Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A language-agnostic `aoc` runner (Python, via uv) plus per-language harness libraries and Taskfiles for Python and C#, so any day can hold several language versions that run in real/test/debug/slow/time/profile modes.

**Architecture:** The runner finds day folders and version folders, picks the input file, and for each version calls that language's Taskfile (`build`, then `run` or `profile`) with `SRC`/`INPUT`/`ARGS` variables. Each language harness parses `--input/--test/--debug/--slow`, runs the parts, checks the answers the solution declares, prints results to stdout and `##aoc` result lines to stderr, and exits 0/1/2. A root Taskfile is the human menu.

**Tech Stack:** Python ≥3.12 with uv and hatchling, pytest, PyYAML; Task 3.55 (go-task); .NET 10 file-based apps (`dotnet run solution.cs` with `#:project`).

**Spec:** `docs/superpowers/specs/2026-12-06-aoc-multilang-tooling-design.md`

## Global Constraints

- Work on a new branch `tooling` cut from `main` (a worktree is fine). Don't touch branch `2016` or its staged files. The spec and this plan are uncommitted files in the main checkout; copy both into the branch in Task 1's commit.
- **Do not install any tools** (no winget/brew/choco/dotnet tool install, no Perl). uv-managed Python packages (pytest, PyYAML, hatchling) are fine. The C# harness uses no NuGet packages.
- Task is installed at `C:\Users\jmorz\AppData\Local\Microsoft\WinGet\Packages\Task.Task_Microsoft.Winget.Source_8wekyb3d8bbwe\task.exe`. A shell started before the install won't have it on PATH; refresh PATH in your shell (don't hardcode this path in code).
- Languages in this build: `python`, `csharp`. Perl/Java aren't built.
- Day folders are `day_NN` (zero-padded). Accept days 1–25; never assume a last day.
- Inputs are `input.txt` and `input.test.txt` in the day folder; gitignore `/solutions/**/input*.txt`.
- Runner→Taskfile variables: `SRC` (version folder), `INPUT` (input file), `ARGS` (subset of `--test --debug --slow`). Paths are absolute and passed **with forward slashes** (`Path.as_posix()`), and Taskfiles double-quote every path.
- Exit codes: `0` ok/skipped/not written/test mode; `1` a declared answer didn't match; `2` crash, missing or empty input, build failure.
- Result line format, one per part, on stderr, exactly: `##aoc part=<n> status=<ok|wrong|skipped|missing>[ ms=<float, 1 decimal>]`. `ms` is present for `ok` and `wrong`.
- Stdout convention: `== Part N` then `=== <answer>`. Skipped part: `== Part N` then `(skipped slow part; rerun with --slow)`. Unwritten part: `== Part N` then `(not written yet)`.
- Answers are compared by string form (`str(x)` / invariant-culture `ToString`), so `1234` and `"1234"` match.
- Input text: normalize `\r\n` to `\n` and strip trailing newlines. Error text `input file not found: <path>` / `input file is empty: <path>`, exit 2.
- If `--input` is missing, the harness uses `../input.txt` (`../input.test.txt` with `--test`) relative to the solution file.
- Year default: if today is in December, this year, else last year. `run` day default: latest `day_NN` in the year. `start` day default: latest + 1.
- Verified on Windows only. Mac/Linux commands are written to be portable (no OS-specific commands are needed for uv/dotnet), but are untested. Say so in the README.

## Review Focus

1. **Repo path containing spaces** (e.g. `C:\Users\First Last\...`): every run must still work. Pinned by `test_run_version_path_with_spaces` (Task 3).
2. **Inputs pasted with CRLF line endings** (Windows editors): `lines` must not carry `\r`. Pinned by `test_crlf_input` (Task 2) and the `csharp` CRLF fixture (Task 6).
3. **A solution that throws**: the runner shows the error output, reports `error`, and exits 2, without crashing itself. Pinned by `test_run_version_crash` (Task 3) and `test_csharp_crash` (Task 6).
4. **A version folder for an unsupported language** (e.g. a `perl/` folder made by hand before Perl exists): clear message `no language support for 'perl' (expected languages/perl/Taskfile.yml)`, exit 2, other versions still run. Pinned by `test_unsupported_language_reported` (Task 4).
5. **A compile error in a C# solution**: reported as `build failed`, exit 2, compiler output shown. Pinned by `test_csharp_build_failure` (Task 6).

---

### Task 1: Project skeleton and layout logic

**Files:**
- Create: `pyproject.toml`, `.gitignore`, `aoc/__init__.py`, `aoc/__main__.py`, `aoc/layout.py`
- Create: `tests/test_layout.py`
- Copy in: `docs/superpowers/specs/2026-12-06-aoc-multilang-tooling-design.md`, `docs/superpowers/plans/2026-12-06-aoc-multilang-tooling.md`

**Interfaces:**
- Produces (`aoc/layout.py`):
  - `@dataclass(frozen=True) class Version: name: str; language: str; path: Path`
  - `language_of(version_name: str) -> str`: text before the first `-`
  - `repo_root() -> Path`: `Path(__file__).resolve().parent.parent`
  - `solutions_dir() -> Path`: env `AOC_SOLUTIONS_DIR` if set, else `repo_root()/"solutions"`
  - `languages_dir() -> Path`: `repo_root()/"languages"`
  - `current_puzzle_year(today: date) -> int`
  - `day_dir(solutions: Path, year: int, day: int) -> Path`
  - `latest_day(year_dir: Path) -> int`: 0 if no day folders
  - `list_versions(day: Path) -> list[Version]`: subfolders (sorted by name), excluding names starting with `.` or `_`
  - `read_day_default(day: Path) -> str | None`: `vars.DEFAULT` from `day/Taskfile.yml`, if present
  - `language_order() -> list[str]`: `[tool.aoc].language_order` from root `pyproject.toml`
  - `select_versions(day: Path, *, version: str | None = None, lang: str | None = None, all_versions: bool = False, preference: list[str]) -> list[Version]`: raises `LookupError` with a clear message when nothing matches

- [ ] **Step 1: Create `pyproject.toml`**: project `aoc-tooling`, `requires-python = ">=3.12"`, dependency `pyyaml`, dev group `pytest`, script `aoc = "aoc.cli:main"`, hatchling build with `[tool.hatch.build.targets.wheel] packages = ["aoc", "languages/python/aoc_harness"]`, and `[tool.aoc] language_order = ["python", "csharp"]`. Create an empty `languages/python/aoc_harness/__init__.py` so the build resolves. `.gitignore`: `/solutions/**/input*.txt`, `.venv/`, `__pycache__/`, `bin/`, `obj/`, `.pytest_cache/`.

- [ ] **Step 2: Write the failing tests** in `tests/test_layout.py`:

```python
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

def test_list_versions_skips_hidden(tmp_path):  # dirs: python, csharp-fast, .vscode, _scratch; file input.txt
    assert [v.name for v in list_versions(tmp_path)] == ["csharp-fast", "python"]
    assert list_versions(tmp_path)[0].language == "csharp"

def test_select_single_version_is_default(tmp_path):  # only csharp/
    assert [v.name for v in select_versions(tmp_path, preference=["python", "csharp"])] == ["csharp"]

def test_select_uses_day_default(tmp_path):  # python/, python-alt/, Taskfile.yml with vars: {DEFAULT: python-alt}
    assert [v.name for v in select_versions(tmp_path, preference=["python"])] == ["python-alt"]

def test_select_uses_preference(tmp_path):  # csharp/, python/, no Taskfile
    assert [v.name for v in select_versions(tmp_path, preference=["python", "csharp"])] == ["python"]

def test_select_lang_version_all(tmp_path):  # python/, python-alt/, csharp/
    assert [v.name for v in select_versions(tmp_path, lang="python", preference=[])] == ["python", "python-alt"]
    assert [v.name for v in select_versions(tmp_path, version="python-alt", preference=[])] == ["python-alt"]
    assert len(select_versions(tmp_path, all_versions=True, preference=[])) == 3

def test_select_errors(tmp_path):
    with pytest.raises(LookupError, match="no versions"):
        select_versions(tmp_path, preference=[])
    # with python/ present:
    with pytest.raises(LookupError, match="no version named 'java'"):
        select_versions(tmp_path, version="java", preference=[])
```

If several versions exist, no `DEFAULT` is set, and no preferred language is present, use the first version by name.

- [ ] **Step 3: Run** `uv run pytest tests/test_layout.py -v`. Expected: FAIL (ImportError).
- [ ] **Step 4: Implement `aoc/layout.py`** with the interfaces above. Use `tomllib` and `yaml.safe_load`. `aoc/__main__.py` calls `aoc.cli.main` (`cli` arrives in Task 4; until then, create a stub `aoc/cli.py` with `def main(argv=None) -> int: return 0`).
- [ ] **Step 5: Run** `uv run pytest tests/test_layout.py -v`. Expected: all PASS.
- [ ] **Step 6: Commit** `feat: project skeleton and day/version layout` (include the spec and plan docs).

---

### Task 2: Python harness, template and language Taskfile

**Files:**
- Create: `languages/python/aoc_harness/__init__.py`, `languages/python/aoc_harness/core.py`
- Create: `languages/python/template/solution.py`, `languages/python/Taskfile.yml`
- Test: `tests/test_python_harness.py`

**Interfaces:**
- Produces (exported from `aoc_harness`):
  - `class Solution`: attributes `input: str`, `use_test_data: bool`, `is_debugging: bool`, `run_slow: bool`; property `lines -> list[str]` (`input.split("\n")`); method `debug(*objects) -> None`; overridable `part_1()`, `part_2()`, `solve() -> tuple`. The defaults raise `NotImplementedError`. A subclass uses `solve` if it overrides it, else `part_1`/`part_2`.
  - `answer(expected)`: decorator; for `solve`, `expected` is a 2-tuple
  - `slow`: decorator
  - `run(cls: type[Solution], argv: list[str] | None = None, solution_file: Path | None = None) -> int`. `solution_file` defaults to `inspect.getfile(cls)`.
- Template `{year}`/`{day}` tokens are replaced by plain string replacement in Task 5.
- Python Taskfile tasks: `build` (no-op), `run`, `profile`.

- [ ] **Step 1: Write the failing tests** in `tests/test_python_harness.py` (`capsys` for output, a helper that writes `tmp_path/"input.txt"`):

```python
def test_run_ok():                # @answer(3) part_1 = len(lines) on "a\nb\nc\n"; @answer("x") part_2
    assert rc == 0; assert "== Part 1\n=== 3" in out
    assert re.search(r"^##aoc part=1 status=ok ms=\d+\.\d$", err, re.M)
def test_wrong_answer():          # @answer(4) returning 3
    assert rc == 1; assert "##aoc part=1 status=wrong" in err; assert "got 3, expected 4" in err
def test_test_mode_skips_check(): # same class, argv adds --test, input.test.txt present
    assert rc == 0; assert "status=ok" in err
def test_answer_compares_as_string():  # @answer(1234) returning "1234"
    assert rc == 0
def test_not_written():           # only part_1 defined
    assert rc == 0; assert "== Part 2\n(not written yet)" in out; assert "##aoc part=2 status=missing" in err
def test_slow():                  # @slow part_1
    # no flags:       status=skipped, out has "(skipped slow part; rerun with --slow)"
    # --slow:         status=ok
    # --test:         status=ok
def test_debug_only_with_flag():  # part_1 calls self.debug("hello")
    # "hello" in out only when --debug
def test_missing_input():         assert rc == 2; assert "input file not found:" in err
def test_empty_input():           assert rc == 2; assert "input file is empty:" in err
def test_crlf_input():            # "a\r\nb\r\n\r\n"
    assert sol.input == "a\nb"; assert sol.lines == ["a", "b"]
def test_solve_combined():        # @answer((1, 2)) def solve: return 1, 2
    assert "##aoc part=1 status=ok" in err and "##aoc part=2 status=ok" in err
def test_solve_partial():         # solve returns (1, None)
    assert "##aoc part=2 status=missing" in err
def test_crash():                 # part_1 raises ValueError("boom")
    assert rc == 2; assert "ValueError: boom" in err
def test_default_input_path(tmp_path):  # solution_file=tmp_path/"python"/"solution.py", no --input
    # reads tmp_path/"input.txt"; with --test reads tmp_path/"input.test.txt"
```

- [ ] **Step 2: Run** `uv run pytest tests/test_python_harness.py -v`. Expected: FAIL (ImportError).
- [ ] **Step 3: Implement `core.py`** with `argparse` for `--input/--test/--debug/--slow`. Time each part with `perf_counter`. A slow part whose decorator returns the skip sentinel reports `skipped`. Return the max exit code over all parts.
- [ ] **Step 4: Run** the tests. Expected: all PASS.
- [ ] **Step 5: Write `template/solution.py`**: header `# https://adventofcode.com/{year}/day/{day}`, `from aoc_harness import Solution, answer, slow, run`, `class Day(Solution)` with `part_1`/`part_2` that `raise NotImplementedError`, and `if __name__ == "__main__": raise SystemExit(run(Day))`.
- [ ] **Step 6: Write `languages/python/Taskfile.yml`** (`version: '3'`, `silent: true`):
  - `build`: no-op.
  - `run`: `uv run -q --project "{{.TASKFILE_DIR}}/../.." python "{{.SRC}}/solution.py" --input "{{.INPUT}}" {{.ARGS}}`
  - `profile`: the same with `python -m cProfile -s tottime`.
- [ ] **Step 7: Manual check.** Copy the template to a scratch folder `x/python/solution.py`, put `a` in `x/input.txt`, then run `task --taskfile languages/python/Taskfile.yml run SRC=<x/python> INPUT=<x/input.txt>`. Expected: two `(not written yet)` parts and exit 0.
- [ ] **Step 8: Commit** `feat: python harness, template and Taskfile`.

---

### Task 3: Launching a version through Task

**Files:**
- Create: `aoc/results.py`, `aoc/launch.py`
- Create fixtures: `tests/fixtures/solutions/2099/day_01/{input.txt,input.test.txt}`, plus `python/solution.py` (correct, with `@answer`), `python-wrong/solution.py`, `python-crash/solution.py`, and `python-slow/solution.py` (`@slow` part 2)
- Test: `tests/test_results.py`, `tests/test_launch.py`

**Interfaces:**
- Consumes: `Version` (Task 1); the Python Taskfile (Task 2).
- Produces:
  - `aoc/results.py`: `@dataclass(frozen=True) class PartResult: part: int; status: str; ms: float | None`, and `parse_result_lines(stderr: str) -> tuple[list[PartResult], str]` (results, stderr with `##aoc` lines removed)
  - `aoc/launch.py`:
    - `class UnsupportedLanguage(Exception)`
    - `@dataclass class RunOutcome: version: Version; exit_code: int; process_ms: float; parts: list[PartResult]; note: str = ""`
    - `find_task() -> str`: `shutil.which("task")`, else raise `RuntimeError("Task not found on PATH; see README setup")`
    - `taskfile_for(version: Version, languages: Path) -> Path`: `version.path/"Taskfile.yml"` if present, else `languages/<lang>/Taskfile.yml`, else raise `UnsupportedLanguage(f"no language support for '{lang}' (expected languages/{lang}/Taskfile.yml)")`
    - `run_version(version: Version, input_path: Path, flags: list[str], *, languages: Path, task_name: str = "run") -> RunOutcome`

`run_version` behaviour:
1. Runs `task --exit-code --taskfile <tf> build SRC=… INPUT=…`. If that fails, return `exit_code=2, note="build failed"` and echo its output.
2. Times `task --exit-code --taskfile <tf> <task_name> SRC=… INPUT=… ARGS=<flags joined>` with `perf_counter`, with stdout inherited and stderr captured. Afterwards it re-emits the non-`##aoc` stderr to `sys.stderr`.
3. First confirm in `task --help` that `--exit-code` passes the command's exit code through. If it doesn't in 3.55, use the flag that does and note it in the code.

- [ ] **Step 1: Write the failing tests.**

```python
# test_results.py
def test_parse_result_lines():
    parts, rest = parse_result_lines("warn\n##aoc part=1 status=ok ms=12.4\n##aoc part=2 status=missing\n")
    assert parts == [PartResult(1, "ok", 12.4), PartResult(2, "missing", None)]
    assert rest == "warn\n"

# test_launch.py  (FIXTURES = Path(__file__).parent / "fixtures" / "solutions"; skip if find_task() raises)
def test_run_version_ok():     o.exit_code == 0; [p.status for p in o.parts] == ["ok", "ok"]; o.process_ms > 0
def test_run_version_wrong():  o.exit_code == 1; o.parts[0].status == "wrong"
def test_run_version_crash():  o.exit_code == 2; "Traceback" in captured stderr
def test_run_version_slow_flag():  # python-slow: no flags -> parts[1].status == "skipped"; ["--slow"] -> "ok"
def test_run_version_test_input(): # flags ["--test"] with input.test.txt -> exit 0
def test_run_version_path_with_spaces(tmp_path):
    # copytree FIXTURES/2099/day_01 to tmp_path/"has space"/"day_01"; run python version -> exit_code == 0
def test_taskfile_for_unsupported(tmp_path):
    with pytest.raises(UnsupportedLanguage, match="no language support for 'perl'"): ...
def test_version_taskfile_override(tmp_path):
    # version folder with its own Taskfile.yml -> taskfile_for returns it
```

- [ ] **Step 2: Run** `uv run pytest tests/test_results.py tests/test_launch.py -v`. Expected: FAIL (ImportError).
- [ ] **Step 3: Implement** `results.py` and `launch.py`.
- [ ] **Step 4: Run** the tests. Expected: all PASS.
- [ ] **Step 5: Commit** `feat: run a version through its language Taskfile`.

---

### Task 4: `aoc` CLI (`run`, `list`, `validate`) and root Taskfile

**Files:**
- Modify: `aoc/cli.py` (replace the stub)
- Create: `aoc/report.py`, `Taskfile.yml` (root)
- Create fixture: `tests/fixtures/solutions/2099/day_02/` with inputs, `python/` (correct) and `perl/` (any file; unsupported language)
- Test: `tests/test_report.py`, `tests/test_cli.py`

**Interfaces:**
- Consumes: Tasks 1 and 3.
- Produces:
  - `aoc/report.py`: `format_summary(outcomes: list[RunOutcome]) -> str`. One row per version with columns `version`, `part 1`, `part 2`, `solve`, `process`. A part shows its status, `error` if exit 2 with no result line, or the `note` if set. `solve` is the sum of part `ms` (`-` if none). Times are shown as `12.4 ms` / `1.23 s` (≥1000 ms).
  - `aoc/cli.py`: `main(argv: list[str] | None = None) -> int`
    - `run [DAY] [--year Y] [--lang L | --version V | --all] [--test] [--debug] [--slow] [--time] [--profile]`
    - `list [--year Y]`: prints `day_NN: v1, v2`, one line per day
    - `validate YEAR`: every day folder, default version, real input; a day without `input.txt` shows `no input`
  - `run` prints the summary when `--time` is given or more than one version ran. It returns the max exit code across versions. An `UnsupportedLanguage` or `LookupError` prints the message, counts as exit 2 for that version, and the remaining versions still run. `--profile` uses `task_name="profile"`.
- Root `Taskfile.yml` tasks, each passing `{{.CLI_ARGS}}` to `uv run -q aoc …`: `run`, `all` (`run --all`), `start`, `list`, `validate`, `test` (`uv run pytest`).

- [ ] **Step 1: Write the failing tests.**

```python
# test_report.py
def test_format_summary():
    # two outcomes: python ok/ok 10.0+2.5 ms, process 210 ms; csharp-x exit 2 note "build failed"
    s = format_summary(...)
    assert "python" in s and "12.5 ms" in s and "210.0 ms" in s and "build failed" in s

# test_cli.py  (monkeypatch AOC_SOLUTIONS_DIR to the fixtures dir)
def test_run_all_day1():           assert main(["run", "1", "--year", "2099", "--all"]) == 2   # includes python-crash
                                   # capsys out contains "python-wrong" and "wrong"
def test_run_single_default():     assert main(["run", "1", "--year", "2099", "--version", "python"]) == 0
def test_run_time_prints_table():  # --version python --time -> "process" header in out
def test_unsupported_language_reported():
    assert main(["run", "2", "--year", "2099", "--all"]) == 2
    # out/err contains "no language support for 'perl'" and python row shows ok
def test_list():                   # out contains "day_01: python, python-crash, python-slow, python-wrong"
def test_missing_day():            assert main(["run", "9", "--year", "2099"]) == 2  # message names the path
```

- [ ] **Step 2: Run** `uv run pytest tests/test_report.py tests/test_cli.py -v`. Expected: FAIL.
- [ ] **Step 3: Implement** `report.py`, `cli.py` and the root `Taskfile.yml`.
- [ ] **Step 4: Run** `uv run pytest -v`. Expected: all PASS.
- [ ] **Step 5: Manual check.** With `$env:AOC_SOLUTIONS_DIR` set to `tests/fixtures/solutions`, run `task all -- 1 --year 2099`. Expected: a four-row table and a non-zero exit.
- [ ] **Step 6: Commit** `feat: aoc run/list/validate CLI and root Taskfile`.

---

### Task 5: `aoc start` scaffolding

**Files:**
- Create: `aoc/scaffold.py`
- Modify: `aoc/cli.py` (add the `start` subcommand)
- Test: `tests/test_scaffold.py`

**Interfaces:**
- Consumes: `day_dir`, `latest_day`, `language_of`, `languages_dir` (Task 1); `languages/<lang>/template/` (Tasks 2 and 6).
- Produces: `start(solutions: Path, languages: Path, year: int, day: int | None, lang: str, version_name: str | None = None) -> list[Path]` (the files it created). CLI: `start [DAY] [--year Y] [--lang L] [--as NAME]`, where `--lang` defaults to the first entry of `language_order()`. It prints each created path.
  - Creates the day folder, empty `input.txt` and `input.test.txt` (only if missing), and copies every file from `languages/<lang>/template/` into `day/<version_name or lang>/`, replacing `{year}`, `{day}` and `{day02}` by plain string replacement (no `str.format`).
  - Errors (`ValueError`, CLI exit 2): unknown language (no template folder); `--as` name whose language isn't `lang`; day outside 1–25. It raises `FileExistsError` if the version folder already exists.

- [ ] **Step 1: Write the failing tests** (`tmp_path` solutions dir, real `languages_dir()`):

```python
def test_start_creates_day_and_python(tmp_path):
    made = start(tmp_path, languages_dir(), 2016, 4, "python")
    d = tmp_path / "2016" / "day_04"
    assert (d / "input.txt").exists() and (d / "input.test.txt").exists()
    text = (d / "python" / "solution.py").read_text()
    assert "adventofcode.com/2016/day/4" in text and "{year}" not in text
def test_start_second_language_keeps_inputs(tmp_path):
    # write "data" to input.txt after first start; start csharp -> input.txt still "data", csharp/solution.cs exists
def test_start_named_variant(tmp_path):    # version_name="python-fast" -> day_04/python-fast/solution.py
def test_start_rejects_mismatched_name(tmp_path):
    with pytest.raises(ValueError, match="python-fast"): start(..., "csharp", "python-fast")
def test_start_existing_version(tmp_path): # second identical call -> FileExistsError
def test_start_next_day(tmp_path):         # day_02 exists -> start(..., None, "python") creates day_03
def test_start_unknown_language(tmp_path): # "cobol" -> ValueError mentioning languages/cobol/template
```

The `csharp` test needs Task 6's template. Mark it `pytest.mark.skipif` when `languages/csharp/template` is missing, so it passes once Task 6 lands.

- [ ] **Step 2: Run** `uv run pytest tests/test_scaffold.py -v`. Expected: FAIL.
- [ ] **Step 3: Implement** `scaffold.py` and the `start` subcommand.
- [ ] **Step 4: Run** `uv run pytest -v`. Expected: PASS (the csharp test skipped).
- [ ] **Step 5: Commit** `feat: aoc start scaffolds days and language versions`.

---

### Task 6: C# harness, template, Taskfile

**Files:**
- Create: `languages/csharp/AoC.Harness/AoC.Harness.csproj` (`net10.0` class library, nullable enabled, no packages)
- Create: `languages/csharp/AoC.Harness/Solution.cs`, `Attributes.cs`, `Harness.cs`
- Create: `languages/csharp/template/solution.cs`, `languages/csharp/Taskfile.yml`
- Create fixtures: `tests/fixtures/solutions/2099/day_03/{input.txt (CRLF line endings, 3 lines), input.test.txt}`, plus `csharp/`, `csharp-wrong/`, `csharp-crash/`, `csharp-slow/`, `csharp-broken/` (doesn't compile), and `csharp-solve/` (combined `Solve`). Each has a `solution.cs` whose `#:project` is `../../../../../../languages/csharp/AoC.Harness/AoC.Harness.csproj`.
- Test: `tests/test_csharp_e2e.py`

**Interfaces:**
- Consumes: the runner contract (Global Constraints); `run_version` (Task 3).
- Produces (namespace `AoC`):
  - `public abstract class Solution`: `string Input`, `string[] Lines`, `bool UseTestData`, `bool IsDebugging`, `bool RunSlow`, `void Debug(params object?[] items)`, `virtual object? Part1()`, `virtual object? Part2()`, `virtual (object? Part1, object? Part2) Solve()`. The defaults throw `NotImplementedException`. `Solve` is used when the subclass overrides it (checked by reflection).
  - `[Answer(params object[] expected)]`: one value on `Part1`/`Part2`, two on `Solve`.
  - `[Slow]`
  - `public static class Harness { public static int Run<T>(string[] args, [CallerFilePath] string callerFile = "") where T : Solution, new(); }`. `callerFile` drives the default `../input.txt`.
  - Answers are compared with `Convert.ToString(x, CultureInfo.InvariantCulture)`. `NotImplementedException` means `missing`; any other exception means exit 2 with `ex.ToString()` on stderr.
- Template `solution.cs`: `#:project ../../../../languages/csharp/AoC.Harness/AoC.Harness.csproj`, a header comment with `{year}`/`{day}`, `using AoC;`, `return Harness.Run<Day>(args);`, and `class Day : Solution` with `Part1`/`Part2` throwing `NotImplementedException`.
- `languages/csharp/Taskfile.yml` (`silent: true`):
  - `build`: `dotnet build "{{.SRC}}/solution.cs"`
  - `run`: `dotnet run --no-build "{{.SRC}}/solution.cs" -- --input "{{.INPUT}}" {{.ARGS}}`. First confirm `--no-build` works for file-based apps. If not, drop it and note that `run` re-checks the build.
  - `profile`: a `preconditions` check `command -v dotnet-trace` with msg `dotnet-trace is not installed (dotnet tool install --global dotnet-trace)`, then `dotnet-trace collect -- dotnet run …`.

- [ ] **Step 1: Write the failing tests** in `tests/test_csharp_e2e.py`. Use `run_version` on each fixture and skip if `dotnet` or `task` is missing.

```python
def test_csharp_ok():          o.exit_code == 0; statuses == ["ok", "ok"]   # Lines.Length == 3 despite CRLF
def test_csharp_wrong():       o.exit_code == 1; parts[0].status == "wrong"; "expected" in stderr
def test_csharp_crash():       o.exit_code == 2; "InvalidOperationException" in stderr
def test_csharp_slow():        no flags -> parts[1].status == "skipped"; ["--slow"] -> "ok"
def test_csharp_test_mode():   ["--test"] -> exit 0
def test_csharp_solve():       statuses == ["ok", "ok"]
def test_csharp_not_written(): # scaffold via start() into tmp solutions? No: the template's #:project depth is
                               # only valid under solutions/, so copy the template to
                               # tests/fixtures/solutions/2099/day_04/csharp in setup with the depth fixed to 6,
                               # and delete it afterwards. Expect statuses ["missing", "missing"], exit 0.
def test_csharp_build_failure(): o.exit_code == 2; o.note == "build failed"
```

- [ ] **Step 2: Run** `uv run pytest tests/test_csharp_e2e.py -v`. Expected: FAIL (no Taskfile/harness).
- [ ] **Step 3: Implement** the harness, the Taskfile and the template, with the same output strings and result lines as the Python harness.
- [ ] **Step 4: Run** `uv run pytest -v`. Expected: all PASS, including the csharp scaffold test from Task 5.
- [ ] **Step 5: Commit** `feat: csharp harness, template and Taskfile`.

---

### Task 7: README and Windows walkthrough

**Files:**
- Modify: `README.md`

- [ ] **Step 1: Write `README.md`.** Cover:
  - Setup per OS: uv, .NET 10 SDK, Task (`winget install Task.Task` / `brew install go-task` / package manager). Note: "macOS and Linux: written to work, not yet tested."
  - The layout, and the menu commands (`task start/run/all/list/validate/test`, with `task run -- 3 --year 2016 --lang python` examples).
  - The modes.
  - Inputs are gitignored: paste them into `input.txt` / `input.test.txt`.
  - **Adding a language**: the `SRC`/`INPUT`/`ARGS` contract, the required `build`/`run` tasks, exit codes, the `##aoc` line format, the stdout convention, the harness feature list, and the `template/` tokens.
  - Per-day `Taskfile.yml` `DEFAULT`, and per-version Taskfile overrides.
- [ ] **Step 2: Walk through "Done means" on Windows** in a fresh PowerShell from the repo root. Each step should succeed as described:
  - `task start -- 1 --year 2098 --lang python`, then `task start -- 1 --year 2098 --lang csharp`
  - Put `1` in `input.txt` and `input.test.txt`. `task all -- 1 --year 2098` shows both versions as `missing`, exit 0.
  - Implement a trivial `Part1` returning the line count in both. Add an `Answer` of 1 in one version and 2 in the other. `task all -- 1 --year 2098` shows ok / wrong, exit 1.
  - `--test`, `--debug`, `--slow`, `--time` each behave as described.
  - `task run -- 1 --year 2098 --lang python --profile` prints cProfile output. The csharp `--profile` prints the dotnet-trace install message.
  - `task test`: all green.
  - Delete `solutions/2098`.
- [ ] **Step 3: Commit** `docs: README for multi-language tooling`.
