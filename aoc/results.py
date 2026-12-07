"""Parse the `##aoc` result lines a harness writes to stderr."""

import re
from dataclasses import dataclass

RESULT_RE = re.compile(r"^##aoc part=(\d+) status=(ok|wrong|skipped|missing)(?: ms=([\d.]+))?\s*$")


@dataclass(frozen=True)
class PartResult:
    part: int
    status: str
    ms: float | None


def parse_result_lines(stderr: str) -> tuple[list[PartResult], str]:
    """Return the parsed result lines and the rest of stderr with them removed."""
    parts: list[PartResult] = []
    rest: list[str] = []
    for line in stderr.splitlines(keepends=True):
        m = RESULT_RE.match(line)
        if m:
            parts.append(PartResult(int(m.group(1)), m.group(2), float(m.group(3)) if m.group(3) else None))
        else:
            rest.append(line)
    return parts, "".join(rest)
