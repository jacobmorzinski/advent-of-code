# https://adventofcode.com/2026/day/1

import collections
import operator
import functools

from aoc_harness import Solution, answer, run, slow  # noqa: F401


class Day(Solution):
    @answer(399060480)
    def part_1(self):
        counter = collections.Counter(self.lines)
        common_tups = counter.most_common(3)
        commons = [int(s) for [s,_i] in common_tups]
        prod = functools.reduce(operator.mul, commons, 1)
        return (prod)

    @answer(539944710)
    def part_2(self):
        counter = collections.Counter(self.lines)
        common_tups = (counter.most_common())[-3:]
        commons = [int(s) for [s,_i] in common_tups]
        prod = functools.reduce(operator.mul, commons, 1)
        return (prod)


if __name__ == "__main__":
    raise SystemExit(run(Day))
