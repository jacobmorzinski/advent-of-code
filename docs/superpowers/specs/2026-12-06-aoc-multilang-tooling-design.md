# Multi-language Advent of Code tooling — design

Date: 2026-12-06
Status: draft, awaiting approval

## Intent

One Advent of Code repository that works the same on Windows, macOS and Linux,
where any puzzle day can have one or more solutions in different languages
(and more than one version in the same language). The point is twofold:
**comparing** different solutions to the same puzzle, and **learning** new
languages by solving puzzles in them.

The tooling is modelled on xavdid's `advent` runner and `solutions/base.py`
(`C:\Users\jmorz\Documents\GitHub\xavdid-advent-of-code`), generalized so that
the part that *finds and launches* a solution is language-agnostic, and the
part that *reads input, debugs, checks answers and prints results* is a small
harness library re-implemented once per language.

This is tooling only. Puzzle solutions are not part of this work.

## Goals

- Locate and launch a day's solution in any supported language, in these modes:
  - **real**: run on `input.txt`, check the answers the solution declares.
  - **test**: run on `input.test.txt`, print results, check nothing.
  - **debug**: same as real or test, but the solution's `debug()` output shows.
  - **slow**: allow parts marked slow to run (otherwise they're skipped with a notice).
  - **time**: report wall-clock time per version.
  - **profile**: run under the language's own profiler.
- Run one version, every version of one language, or every version for a day.
- Scaffold a new day, or a new language version of an existing day, from a template.
- Work identically from PowerShell, macOS and Linux shells.
- Adding a new language = adding one folder under `languages/`.

**Languages in this build: Python and C# only.** Perl and Java are the next
languages. The contract and layout must suit them (the idioms below are kept
as guidance), but their folders aren't built now.

Installed on this machine: Python (via `uv`), .NET 10.0.402, Task 3.55.0
(installed globally by the user via winget). **Do not install any tools.**

## Non-goals (for v1)

- Puzzle solutions themselves.
- Downloading inputs automatically (session-cookie fetch). Inputs are pasted by
  hand into `input.txt` / `input.test.txt`. Can be added later to `start`.
- A blog. Leave room for a top-level `blog/` later; nothing is built now.
- Migrating the existing `2015/` (Python) and `2016/` (Perl) folders into the
  new layout. The layout must allow it later, but v1 doesn't do it.
- Checking expected answers for example input. Test mode only runs and prints;
  deeper example checks belong to each language's own unit-test tooling.

## Anti-goals

- The runner must **not** know puzzle answers. Answer checking lives inside each
  solution via its language harness (like xavdid's `@answer`).
- No per-day boilerplate that repeats "how to run Python" hundreds of times.
- No requirement that all versions print identical output.
- No bash-only scripts; nothing that silently breaks on Windows.

## Constraints

- Puzzle inputs are **not committed**. `solutions/**/input*.txt` is gitignored.
  The current repo has inputs committed in history. The user is willing to
  rewrite this repo or start a new one; that's a separate step, not part of
  this build (see "Left open").
- Task (go-task, Taskfile v3) is the command menu, installed globally
  (`winget install Task.Task` / `brew install go-task` / the distro package),
  invoked as plain `task`. Not pinned in the project.
- **Verification:** verified on Windows only. macOS and Linux recipes (Task
  `platforms:`, path handling, shebangs) are written carefully but not tested.
  A CI matrix across three operating systems is a possible follow-up, not part
  of this build.
- The runner engine is Python, run through `uv` (installed, works on all three OSes).
- (For the later Perl work) Git-for-Windows' perl isn't normally on PowerShell's
  PATH. The Perl Taskfile will need to document Strawberry Perl, or another perl
  on PATH, for Windows.
- Profilers that aren't installed (e.g. dotnet-trace) aren't installed by the
  build. `profile` tasks may be written, but must fail with a clear "install X"
  message when the tool is missing. Python's `profile` uses cProfile from the
  standard library.
- Puzzle years from 2025 on have 12 days, earlier years 25. Don't hardcode 25.
  Accept 1–25, and don't assume day 25 or any particular last day.

## Approaches considered

1. **Per-language folders, each with its own Taskfile (chosen).**
   `languages/<lang>/` holds the harness library, a starter template, and a
   Taskfile with `build`, `run` and `profile` tasks. The Python runner finds
   versions and calls the right Taskfile. A version folder can carry its own
   Taskfile to override the language default. This makes real use of Task:
   per-OS commands via `platforms:`, and up-to-date build checks via
   `sources`/`generates`. Adding a language means adding one folder. Cost: one
   extra `task` process per run, which is negligible next to JVM/.NET startup.
2. **Launch recipes as data inside the runner** (`languages.toml`). Simpler and
   slightly faster, but OS differences become the runner's problem, and Task
   only shows up as the top-level menu.
3. **A Taskfile in every day.** Transparent, but lots of duplication, and the
   root Taskfile can't discover them (no wildcard `includes`).

Also rejected earlier: a runner that knows each day's answers and compares
output (the user wants solutions to check themselves), and same-folder
`solution.<ext>` files (Perl and Prolog both use `.pl`).

## Layout

```
Taskfile.yml                 # root menu: run, start, all, validate, ...
pyproject.toml               # uv project for the runner (+ Python harness)
aoc/                         # runner engine (Python package; CLI entry `aoc`)
languages/
  python/  Taskfile.yml  harness/...  template/solution.py
  csharp/  Taskfile.yml  AoC.Harness/AoC.Harness.csproj ...  template/solution.cs
  perl/    (later) Taskfile.yml  lib/AoC/Base.pm  template/solution.pl
  java/    (later) Taskfile.yml  src/aoc/...  template/Solution.java
solutions/
  2016/
    day_03/
      input.txt              # gitignored
      input.test.txt         # gitignored
      Taskfile.yml           # optional: DEFAULT version for this day
      perl/solution.pl
      perl-regex/solution.pl # a second Perl version
      java/Solution.java
      java/Taskfile.yml      # optional: overrides languages/java run recipe
docs/
```

**Version folders.** Each subfolder of a day is one *version*. The language is
the part of the folder name before the first `-` (`perl-regex` → `perl`). The
runner never guesses a language from file extensions.

## The runner ↔ language contract

The runner calls the language's Taskfile (or the version's own Taskfile if it
has one) with these Task variables:

| Variable | Meaning |
|---|---|
| `SRC`   | absolute path of the version folder |
| `INPUT` | absolute path of the input file to use |
| `ARGS`  | harness flags: any of `--test`, `--debug`, `--slow` |

Required tasks in every language Taskfile:

- `build`: make the version runnable. Can be a no-op (Python, Perl). For C#/Java,
  compile the harness and/or solution; should use `sources`/`generates` so
  it's fast when nothing has changed.
- `run`: launch the solution with `--input {{.INPUT}} {{.ARGS}}`.

Optional: `profile` (same as `run`, under the language profiler). If it's
missing, `--profile` reports "not supported for <lang>".

The runner calls `build` first, separately, then times only `run`.

**Exit codes, from solution to runner** (Task must pass the command's exit code
through; the builder must confirm which Task flag does that, believed to be
`--exit-code`/`-x`):

- `0`: ran. Declared answers matched, or none were declared, or test mode,
  or a part was skipped as slow, or a part isn't written yet.
- `1`: a declared answer didn't match (message on stderr: part, got, expected).
- `2`: crashed or bad/missing input.

**Result lines on stderr (my call, after the builder check).** For each part, the
harness writes one machine-readable line to stderr, e.g.

```
##aoc part=1 status=ok ms=12.4
##aoc part=2 status=missing
```

`status` is one of `ok`, `wrong`, `skipped` (slow), `missing` (not written).
`ms` is the time spent inside that part (or inside `solve` for a combined
solution). The runner reads these lines, hides them from normal output, and
uses them for the summary table. The table shows both the **solve time**
(from `ms`) and the **process time** (wall clock of the `run` task, which
includes runtime startup and Java source compilation). Solutions are compared
fairly on solve time, and process time stays visible. If the lines are missing
(a solution run without the harness), the runner falls back to the exit code
and process time.

**Unwritten vs. absent parts (my call).** Templates start with both parts as
"not written yet" stubs. An unwritten part prints a notice, reports
`status=missing`, and doesn't fail the run, so working on part 1 shows as
normal. A day with no part 2 (the last day of a year) simply leaves part 2
unwritten. The harness never needs to know which day is the last.

**stdout** is free-form. Harnesses follow xavdid's convention by default:

```
== Part 1
=== 1223326

== Part 2
=== 21070419
```

## Harness library (one per language)

Each language gets a small library offering the same features. The idioms
differ per language:

- **Argument parsing**: `--input PATH`, `--test`, `--debug`, `--slow`.
  If `--input` is missing, default to `../input.txt` (or `../input.test.txt`
  with `--test`) relative to the solution file. Then a solution can also be
  run directly, or from an IDE debugger, without the runner.
- **Input**: read the file, strip trailing newlines, error clearly (exit 2) if
  it's missing or empty. Convenience helpers for lines / ints are welcome but
  optional.
- **`debug(...)`**: prints only with `--debug`.
- **Slow parts**: a part marked slow is skipped with a notice unless `--slow` or
  `--test` is given (same rule as xavdid's `@slow`).
- **Declared answers**: a solution declares its expected answer per part. They're
  checked after each part unless `--test`. A mismatch means exit 1.
- **Part shapes**: support separate `part1`/`part2` and a combined `solve`
  returning both. Part 2 may be absent (the last day of a year).
- **Printing**: as in the stdout convention above, plus the `##aoc` result
  lines on stderr, with per-part timing measured inside the harness.

Expected idioms (the builder may refine them):

- **Python**: xavdid's `base.py` minus input-path resolution and `_year`/`_day`:
  a base class, `@answer(...)`, `@slow`.
- **Perl**: an `AoC::Base` module. No decorators, so answers are declared, e.g.
  `answer(1 => 1223326, 2 => 21070419)`, and slow parts by a flag or a wrapper.
- **C#**: `[Answer(1223326)]` and `[Slow]` attributes on `Part1`/`Part2`/`Solve`,
  read by reflection. Solutions are .NET 10 file-based apps (`dotnet run solution.cs`)
  that reference the harness project with a `#:project` directive.
- **Java**: `@Answer(...)` / `@Slow` annotations, read by reflection. Harness
  compiled once to a jar. Solutions are launched as source files
  (`java -cp harness.jar Solution.java`).

## Runner CLI (`aoc`, run via `uv run aoc`)

```
aoc run   [DAY] [--year Y] [--lang L | --version V | --all]
          [--test] [--debug] [--slow] [--time] [--profile]
aoc start [DAY] [--year Y] [--lang L] [--as VERSION_NAME]
aoc list  [--year Y]            # days and their versions
```

- **Year default**: the current puzzle year (December → this year, otherwise the
  previous year), as in xavdid's `current_puzzle_year`.
- **Day default**: for `run`, the latest day folder in that year. For `start`, the
  next day with no folder.
- **Which version(s) `run` picks**:
  - `--version V` → that folder.
  - `--lang L` → every version whose language is L.
  - `--all` → every version of the day.
  - Otherwise, the *default version*: the only version if there's one; else
    `DEFAULT` from the day's `Taskfile.yml` vars; else the first match in a
    repo-wide language preference list (stored in one root place, builder's choice).
- **Several versions**: run one after another, then print a summary table:
  version, per-part status (ok / wrong / skipped / missing, or error for the
  whole run), solve time, process time.
  Overall exit code is non-zero if any failed.
- **`start`**: creates the day folder, empty `input.txt` / `input.test.txt`,
  and copies `languages/<L>/template/` into `day_NN/<L or VERSION_NAME>/`,
  filling in `{year}` / `{day}` placeholders. It never overwrites existing files.
  Adding a version to an existing day is the normal way to start a second language.

## Root Taskfile

A thin menu over the runner. Passes arguments through with `{{.CLI_ARGS}}`, e.g.

```
task run -- 3 --year 2016 --lang perl
task all -- 3 --year 2016
task start -- 4 --lang java
task validate -- 2016          # every day's default version, real mode
```

Exact task names are the builder's call.

## Left to the builder

- Internal structure of the `aoc` package, argument parser details, output styling.
- The exact harness API names in each language, following the idioms above.
- Where the language preference list lives.
- How Python solutions import the Python harness (uv workspace, path, etc.).
- How the C#/Java harness builds are cached and invalidated.
- Profile commands per language (cProfile, Devel::NYTProf, dotnet-trace or
  dotnet-counters, Java Flight Recorder).
- A `.gitignore` covering inputs and build outputs.

## Done means

- On Windows, from PowerShell: `task start` creates a day with a Python
  version and a C# version. Both run in real, test, debug and slow modes, with
  `--time`. `--all` prints the summary table. A wrong declared answer exits
  non-zero. Python `--profile` works.
- The harness libraries have their own small tests.
- The macOS/Linux recipes are written but marked untested.

## Left open (the user decides later; not part of this build)

- Perl and Java language folders.
- A CI matrix for macOS and Linux.

- Whether to rewrite this repo's history to purge committed inputs, or start a
  fresh repository and move code over.
- Migrating `2015/` and `2016/` into `solutions/`.
- Automatic input download, blog.
