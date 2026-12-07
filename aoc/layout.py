"""Where things live: years, days, and the language versions inside a day."""

import os
import re
import tomllib
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import yaml

DAY_RE = re.compile(r"^day_(\d+)$")


@dataclass(frozen=True)
class Version:
    name: str
    language: str
    path: Path


def language_of(version_name: str) -> str:
    """`perl-regex` -> `perl`: the language is the name up to the first dash."""
    return version_name.split("-", 1)[0]


def repo_root() -> Path:
    return Path(__file__).resolve().parent.parent


def solutions_dir() -> Path:
    override = os.environ.get("AOC_SOLUTIONS_DIR")
    return Path(override).resolve() if override else repo_root() / "solutions"


def languages_dir() -> Path:
    return repo_root() / "languages"


def current_puzzle_year(today: date) -> int:
    """December belongs to this year's puzzles; any other month to last year's."""
    return today.year if today.month == 12 else today.year - 1


def day_dir(solutions: Path, year: int, day: int) -> Path:
    return solutions / str(year) / f"day_{day:02}"


def latest_day(year_dir: Path) -> int:
    if not year_dir.is_dir():
        return 0
    days = [int(m.group(1)) for p in year_dir.iterdir() if p.is_dir() and (m := DAY_RE.match(p.name))]
    return max(days, default=0)


def list_versions(day: Path) -> list[Version]:
    if not day.is_dir():
        return []
    return [
        Version(p.name, language_of(p.name), p)
        for p in sorted(day.iterdir(), key=lambda p: p.name)
        if p.is_dir() and not p.name.startswith((".", "_"))
    ]


def read_day_default(day: Path) -> str | None:
    taskfile = day / "Taskfile.yml"
    if not taskfile.is_file():
        return None
    data = yaml.safe_load(taskfile.read_text(encoding="utf-8")) or {}
    default = (data.get("vars") or {}).get("DEFAULT")
    return str(default) if default else None


def language_order() -> list[str]:
    with open(repo_root() / "pyproject.toml", "rb") as f:
        config = tomllib.load(f)
    return list(config.get("tool", {}).get("aoc", {}).get("language_order", []))


def select_versions(
    day: Path,
    *,
    version: str | None = None,
    lang: str | None = None,
    all_versions: bool = False,
    preference: list[str],
) -> list[Version]:
    versions = list_versions(day)
    if not versions:
        raise LookupError(f"no versions in {day} (try `task start`)")

    if version is not None:
        chosen = [v for v in versions if v.name == version]
        if not chosen:
            raise LookupError(f"no version named '{version}' in {day}")
        return chosen
    if lang is not None:
        chosen = [v for v in versions if v.language == lang]
        if not chosen:
            raise LookupError(f"no '{lang}' versions in {day}")
        return chosen
    if all_versions or len(versions) == 1:
        return versions

    default = read_day_default(day)
    if default is not None:
        chosen = [v for v in versions if v.name == default]
        if not chosen:
            raise LookupError(f"DEFAULT '{default}' in {day / 'Taskfile.yml'} is not a version folder")
        return chosen
    for preferred in preference:
        for v in versions:
            if v.language == preferred:
                return [v]
    return versions[:1]
