#:project ../../../../../../languages/csharp/AoC.Harness/AoC.Harness.csproj
using AoC;

return Harness.Run<Day>(args);

class Day : Solution
{
    [Answer(3)]
    public override object? Part1() => Lines.Length;

    [Answer("abc")]
    public override object? Part2() => string.Concat(Lines);
}
