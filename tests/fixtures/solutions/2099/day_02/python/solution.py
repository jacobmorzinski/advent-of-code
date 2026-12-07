from aoc_harness import Solution, answer, run


class Day(Solution):
    @answer(5)
    def part_1(self):
        return int(self.input)


if __name__ == "__main__":
    raise SystemExit(run(Day))
