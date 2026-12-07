#:project ../../../../../../languages/csharp/AoC.Harness/AoC.Harness.csproj
using AoC;

return Harness.Run<Day>(args);

class Day : Solution
{
    // declares an answer but returns nothing: must count as wrong, not "not written"
    [Answer(42)]
    public override object? Part1() => null;
}
