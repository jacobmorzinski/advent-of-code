from aoc_harness import Solution, answer, run, slow


class Day(Solution):
    @answer(3)
    def part_1(self):
        return len(self.lines)

    @slow
    def part_2(self):
        return "slow"


if __name__ == "__main__":
    raise SystemExit(run(Day))
