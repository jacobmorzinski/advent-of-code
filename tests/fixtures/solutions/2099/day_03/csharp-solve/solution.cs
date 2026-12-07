#:project ../../../../../../languages/csharp/AoC.Harness/AoC.Harness.csproj
using AoC;

return Harness.Run<Day>(args);

class Day : Solution
{
    [Answer(3, "abc")]
    public override (object? Part1, object? Part2) Solve() => (Lines.Length, string.Concat(Lines));
}
