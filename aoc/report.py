"""The summary table printed after running one or more versions."""

from aoc.launch import RunOutcome

HEADERS = ("version", "part 1", "part 2", "solve", "process")


def format_ms(ms: float) -> str:
    return f"{ms:.1f} ms" if ms < 1000 else f"{ms / 1000:.2f} s"


def _part_cell(outcome: RunOutcome, part: int) -> str:
    for p in outcome.parts:
        if p.part == part:
            return p.status
    return "error" if outcome.exit_code == 2 else "-"


def _row(outcome: RunOutcome) -> tuple[str, ...]:
    if outcome.note:
        return (outcome.version.name, outcome.note, "", "-", "-")
    timed = [p.ms for p in outcome.parts if p.ms is not None]
    solve = format_ms(sum(timed)) if timed else "-"
    return (
        outcome.version.name,
        _part_cell(outcome, 1),
        _part_cell(outcome, 2),
        solve,
        format_ms(outcome.process_ms),
    )


def format_summary(outcomes: list[RunOutcome]) -> str:
    rows = [HEADERS, *(_row(o) for o in outcomes)]
    widths = [max(len(r[i]) for r in rows) for i in range(len(HEADERS))]
    return "\n".join("  ".join(cell.ljust(w) for cell, w in zip(r, widths)).rstrip() for r in rows)
