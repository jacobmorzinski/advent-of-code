from aoc_harness import Solution, answer, run


class Day(Solution):
    @answer(3)
    def part_1(self):
        return len(self.lines)

    @answer("abc")
    def part_2(self):
        return "".join(self.lines)


if __name__ == "__main__":
    raise SystemExit(run(Day))
