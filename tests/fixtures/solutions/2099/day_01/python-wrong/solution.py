from aoc_harness import Solution, answer, run


class Day(Solution):
    @answer(4)
    def part_1(self):
        return len(self.lines)


if __name__ == "__main__":
    raise SystemExit(run(Day))
