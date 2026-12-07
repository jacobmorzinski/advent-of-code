using System.Globalization;

namespace AoC;

/// <summary>
/// Base class for a day's solution. Override Part1/Part2, or Solve when one
/// computation yields both answers. Unwritten parts throw NotImplementedException.
/// </summary>
public abstract class Solution
{
    private string[]? _lines;

    public string Input { get; private set; } = "";
    public string[] Lines => _lines ??= Input.Split('\n');
    public bool UseTestData { get; private set; }
    public bool IsDebugging { get; private set; }
    public bool RunSlow { get; private set; }

    internal void Init(string input, bool useTestData, bool isDebugging, bool runSlow)
    {
        Input = input;
        UseTestData = useTestData;
        IsDebugging = isDebugging;
        RunSlow = runSlow;
    }

    /// <summary>Prints only when run with --debug.</summary>
    public void Debug(params object?[] items)
    {
        if (IsDebugging)
            Console.WriteLine(string.Join(" ", items.Select(i => Convert.ToString(i, CultureInfo.InvariantCulture))));
    }

    public virtual object? Part1() => throw new NotImplementedException();

    public virtual object? Part2() => throw new NotImplementedException();

    public virtual (object? Part1, object? Part2) Solve() => throw new NotImplementedException();
}
