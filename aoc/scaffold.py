"""`aoc start`: create a day folder and a language version from that language's template."""

from pathlib import Path

from aoc.layout import day_dir, language_of, latest_day


def _fill(text: str, year: int, day: int) -> str:
    return text.replace("{year}", str(year)).replace("{day02}", f"{day:02}").replace("{day}", str(day))


def start(
    solutions: Path,
    languages: Path,
    year: int,
    day: int | None,
    lang: str,
    version_name: str | None = None,
) -> list[Path]:
    """Create the day (if needed) and a new version folder. Returns the files created."""
    name = version_name or lang
    if language_of(name) != lang:
        raise ValueError(f"version name '{name}' must start with '{lang}' (e.g. {lang}-fast)")
    template = languages / lang / "template"
    if not template.is_dir():
        raise ValueError(f"no template for '{lang}' (expected languages/{lang}/template)")
    if day is None:
        day = latest_day(solutions / str(year)) + 1
    if not 1 <= day <= 25:
        raise ValueError(f"day {day} is not in 1-25")

    folder = day_dir(solutions, year, day)
    target = folder / name
    if target.exists():
        raise FileExistsError(f"version already exists: {target}")

    created: list[Path] = []
    folder.mkdir(parents=True, exist_ok=True)
    for input_name in ("input.txt", "input.test.txt"):
        path = folder / input_name
        if not path.exists():
            path.touch()
            created.append(path)

    for src in sorted(p for p in template.rglob("*") if p.is_file()):
        dest = target / src.relative_to(template)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(_fill(src.read_text(encoding="utf-8"), year, day), encoding="utf-8")
        created.append(dest)
    return created
