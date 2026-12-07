#:project ../../../../../../languages/csharp/AoC.Harness/AoC.Harness.csproj
using AoC;

return Harness.Run<Day>(args);

class Day : Solution
{
    [Answer(4)]
    public override object? Part1() => Lines.Length;
}
