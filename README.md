# advent-of-code

Advent of Code solutions in several languages, with tooling that can run any
day in any language — or every language version of a day side by side.

- A small **runner** (`aoc`, Python via uv) finds a day's versions, picks the
  input, launches each version and prints a comparison table.
- Each **language** has a harness library, a starter template and a Taskfile
  that says how to build and run it. Today: **Python** and **C#**.
- [Task](https://taskfile.dev) is the menu on top.

Design notes: [docs/superpowers/specs/2026-12-06-aoc-multilang-tooling-design.md](docs/superpowers/specs/2026-12-06-aoc-multilang-tooling-design.md)

## Setup

Install these once, then run `uv sync` in the repo.

| Tool | Windows | macOS | Linux |
|---|---|---|---|
| [uv](https://docs.astral.sh/uv/) | `winget install astral-sh.uv` | `brew install uv` | `curl -LsSf https://astral.sh/uv/install.sh \| sh` |
| [Task](https://taskfile.dev) | `winget install Task.Task` | `brew install go-task` | your package manager, or taskfile.dev/installation |
| [.NET 10 SDK](https://dotnet.microsoft.com/download) (for C#) | `winget install Microsoft.DotNet.SDK.10` | `brew install dotnet` | your package manager |

To install dotnet-trace: `dotnet tool install --global dotnet-trace`

> Verified on Windows. macOS and Linux use the same commands and are written to
> work, but haven't been tested yet.

## Everyday use

Arguments go after `--`. Year defaults to the current puzzle year (December →
this year, otherwise last year).

```
task start -- 4                         # new day 4 in the default language (python)
task start -- 4 --lang csharp           # add a C# version to day 4
task start -- 4 --as python-fast        # a second Python version
task run -- 4                           # run day 4's default version
task run -- 4 --lang python             # every Python version of day 4
task run -- 4 --version python-fast     # one specific version
task all -- 4                           # every version, with a comparison table
task list -- --year 2016                # days and their versions
task validate -- 2016                   # every day's default version, real input
task test                               # the tooling's own tests
```

Modes for `run` / `all`:

| Flag | Effect |
|---|---|
| *(none)* | real input (`input.txt`); declared answers are checked |
| `--test` | example input (`input.test.txt`); nothing is checked, results are just printed |
| `--debug` | show the solution's `debug(...)` output |
| `--slow` | run parts marked slow (otherwise skipped with a notice) |
| `--time` | print the timing table even for a single version |
| `--profile` | run under the language's profiler (Python: cProfile, printed; C#: dotnet-trace if installed, written to `profile.nettrace` in the version folder) |

The table shows each part's status (`ok`, `wrong`, `skipped`, `missing`,
`error`), the **solve** time measured inside the solution, and the
**process** time including runtime startup.

Task exits with its own code (201) when a run fails. For the runner's exact
exit code (1 = wrong answer, 2 = error), call `uv run aoc run ...` directly.

## Layout

```
solutions/{year}/day_NN/
    input.txt, input.test.txt    # not committed (gitignored)
    Taskfile.yml                 # optional: vars: {DEFAULT: python-fast}
    python/solution.py           # one folder per version;
    python-fast/solution.py      #   language = name before the first '-'
    csharp/solution.cs
languages/{lang}/
    Taskfile.yml                 # build / run / profile recipe
    template/                    # copied by `task start`
    ...harness library...
aoc/                             # the runner
tests/                           # the tooling's tests and fixtures
```

**Which version runs by default:** the only one if there's one; otherwise
`DEFAULT` from the day's `Taskfile.yml`; otherwise the first language in
`[tool.aoc] language_order` in `pyproject.toml`.

**Puzzle inputs aren't committed** — paste them into `input.txt` and the example
into `input.test.txt`.

## Writing a solution

Python:

```python
from aoc_harness import Solution, answer, run, slow

class Day(Solution):
    @answer(1223326)          # checked on real input; mismatch = exit 1
    def part_1(self):
        return sum(int(x) for x in self.lines)

    @slow                     # skipped unless --slow / --test
    def part_2(self):
        self.debug("only with --debug")
        ...

if __name__ == "__main__":
    raise SystemExit(run(Day))
```

C#:

```csharp
#:project ../../../../languages/csharp/AoC.Harness/AoC.Harness.csproj
using AoC;

return Harness.Run<Day>(args);

class Day : Solution
{
    [Answer(1223326)]
    public override object? Part1() => Lines.Sum(int.Parse);

    [Slow]
    public override object? Part2() { Debug("only with --debug"); throw new NotImplementedException(); }
}
```

Both also support a combined `solve` / `Solve` returning both answers, with
`@answer((p1, p2))` / `[Answer(p1, p2)]`. A part that isn't written yet
(`NotImplementedError` / `NotImplementedException`, or `None`/`null` with no
declared answer) shows as `missing` and doesn't fail the run. Returning
`None`/`null` from a part that *declares* an answer counts as `wrong`, so a
forgotten `return` can't slip through `validate`.

You can run a solution without the runner (e.g. from an IDE debugger):
`uv run python solutions/2016/day_04/python/solution.py --test` or
`dotnet run solutions/2016/day_04/csharp/solution.cs -- --test`. Without
`--input`, it reads `../input.txt` (or `../input.test.txt` with `--test`).

## Adding a language

Create `languages/<lang>/` with three things.

**1. `Taskfile.yml`** with these tasks. The runner passes three variables, as
absolute paths with forward slashes; quote them.

| Variable | Meaning |
|---|---|
| `SRC` | the version folder |
| `INPUT` | the input file to use |
| `ARGS` | any of `--test --debug --slow` |

- `build` (required, may be a no-op): make the version runnable. Its output is
  only shown if it fails.
- `run` (required): run the solution with `--input "{{.INPUT}}" {{.ARGS}}`.
- `profile` (optional): like `run`, under a profiler.

A version folder can contain its own `Taskfile.yml` to override the language's
recipe for that one version.

**2. A harness library** that every solution uses. It must:

- accept `--input PATH`, `--test`, `--debug`, `--slow`; without `--input`, use
  `../input.txt` (or `../input.test.txt` with `--test`) next to the solution;
- read the input as UTF-8 (with or without a BOM) or UTF-16 (BOM), turn `\r\n`
  into `\n`, strip trailing newlines; if the file is missing or empty, print
  `input file not found: <path>` / `input file is empty: <path>` and exit 2;
- provide `debug(...)` (prints only with `--debug`) and a way to mark a part slow
  (skipped unless `--slow` or `--test`);
- let a solution declare expected answers, compared by string form, and checked
  only without `--test`;
- print to **stdout**, per part: `== Part N` then `=== <answer>`, or
  `(skipped slow part; rerun with --slow)`, or `(not written yet)`;
- print to **stderr**, per part, exactly one line:
  `##aoc part=N status=ok|wrong|skipped|missing[ ms=X.X]` (`ms` = time inside
  that part, one decimal, present for `ok`/`wrong`); on a wrong answer, also
  `Part N: wrong answer: got X, expected Y`;
- exit `0` (ok, skipped, missing, or test mode), `1` (a declared answer didn't
  match) or `2` (crash, bad input). The runner treats any other non-zero exit
  without a `wrong` line (a crash before the harness ran, a missing tool) as `2`.

**3. `template/`**: files copied into a new version folder by `task start`.
`{year}`, `{day}` and `{day02}` are replaced.

Add the language to `[tool.aoc] language_order` if it should be a default, and
add fixtures + tests under `tests/` (see `tests/test_csharp_e2e.py`).
