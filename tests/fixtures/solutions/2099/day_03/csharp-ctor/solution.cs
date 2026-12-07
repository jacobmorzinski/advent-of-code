#:project ../../../../../../languages/csharp/AoC.Harness/AoC.Harness.csproj
using AoC;

return Harness.Run<Day>(args);

class Day : Solution
{
    // throws while the harness constructs the solution, before any part runs
    private readonly int _boom = int.Parse("not a number");

    public override object? Part1() => _boom;
}
