# https://adventofcode.com/2026/day/2

import itertools

from aoc_harness import Solution, answer, run, slow  # noqa: F401


class Day(Solution):

    waypoints = "roygbv"

    def distance(self, current: str, instruction: str):

        c = self.waypoints.find(current)
        if c < 0:
            raise ValueError(f"\"{current}\" not found in waypoints \"{self.waypoints}\"")
        i = self.waypoints.find(instruction)
        if i < 0:
            raise ValueError(f"\"{instruction}\" not found in waypoints \"{self.waypoints}\"")
        
        size = len(self.waypoints)
        dist = 1 + (i - (c+1)) % size
        return dist
    
    @answer(3268)
    def part_1(self):
        instructions = self.lines[0]
        location = self.waypoints[0]
        dist = 0
        for instruction in instructions:
            dist = dist + self.distance(location, instruction)
            # self.debug((instruction, location))
            location = instruction
        return(dist)

    @answer(5575)
    def part_2(self):
        # If you start on "r", you travel the farthest
        # if you use instruction "r", and keep using it.
        # After all "r" are gone, pick the next longest,
        # probably "v", then "b", "g", "y", "o".
        
        # given stating location: "r", sort the instruction by:
        # reverse the waypoints: "vbgyor",
        # rotate until "r" is first,
        # rank instructions in this order.
        instructions = self.lines[0]
        sorted_instructions = sorted(instructions, key=(lambda x: "rvbgyo".find(x)))
        # self.debug(sorted_instructions)
        location = self.waypoints[0]
        dist = 0
        for instruction in sorted_instructions:
            dist = dist + self.distance(location, instruction)
            # self.debug((instruction, location))
            location = instruction
        return(dist)


if __name__ == "__main__":
    raise SystemExit(run(Day))
