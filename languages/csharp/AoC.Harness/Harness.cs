using System.Diagnostics;
using System.Globalization;
using System.Reflection;
using System.Runtime.CompilerServices;

namespace AoC;

/// <summary>
/// C# harness for the `aoc` runner (see README for the contract).
///   args    --input PATH  --test  --debug  --slow
///   stdout  "== Part N" / "=== answer"
///   stderr  "##aoc part=N status=ok|wrong|skipped|missing[ ms=X.X]"
///   exit    0 ok/skipped/missing/test, 1 wrong answer, 2 crash or bad input
/// </summary>
public static class Harness
{
    private static readonly object Skipped = new();
    private static readonly object NotWritten = new();

    public static int Run<T>(string[] args, [CallerFilePath] string callerFile = "") where T : Solution, new()
    {
        string? input = null;
        bool test = false, debug = false, slow = false;
        for (var i = 0; i < args.Length; i++)
        {
            switch (args[i])
            {
                case "--input" when i + 1 < args.Length: input = args[++i]; break;
                case "--test": test = true; break;
                case "--debug": debug = true; break;
                case "--slow": slow = true; break;
                default: Err($"unknown argument: {args[i]}"); return 2;
            }
        }

        var path = input ?? Path.Combine(
            Path.GetDirectoryName(Path.GetDirectoryName(callerFile)) ?? ".",
            test ? "input.test.txt" : "input.txt");
        if (!File.Exists(path))
        {
            Err($"input file not found: {path}");
            return 2;
        }
        var text = File.ReadAllText(path).Replace("\r\n", "\n").TrimEnd('\n');
        if (text.Length == 0)
        {
            Err($"input file is empty: {path}");
            return 2;
        }

        var allowSlow = slow || test;
        var check = !test;

        try
        {
            var solution = new T();
            solution.Init(text, test, debug, slow);
            var solve = typeof(T).GetMethod(nameof(Solution.Solve))!;
            if (solve.DeclaringType != typeof(Solution))
            {
                var expected = solve.GetCustomAttribute<AnswerAttribute>()?.Expected;
                object? v1 = Skipped, v2 = Skipped;
                double ms = 0;
                if (allowSlow || solve.GetCustomAttribute<SlowAttribute>() is null)
                {
                    (v1, v2, ms) = Timed(() => solution.Solve());
                }
                // the combined time is reported on part 1 so totals don't double count
                return Math.Max(
                    Report(1, v1, expected?.ElementAtOrDefault(0), ms, check),
                    Report(2, v2, expected?.ElementAtOrDefault(1), 0.0, check));
            }

            var code = 0;
            foreach (var part in new[] { 1, 2 })
            {
                var method = typeof(T).GetMethod($"Part{part}")!;
                var expected = method.GetCustomAttribute<AnswerAttribute>()?.Expected.FirstOrDefault();
                object? value = Skipped;
                double ms = 0;
                if (allowSlow || method.GetCustomAttribute<SlowAttribute>() is null)
                {
                    (value, _, ms) = Timed(() => (part == 1 ? solution.Part1() : solution.Part2(), null));
                }
                code = Math.Max(code, Report(part, value, expected, ms, check));
            }
            return code;
        }
        catch (Exception ex)
        {
            Err(ex.ToString());
            return 2;
        }
    }

    private static (object?, object?, double) Timed(Func<(object?, object?)> call)
    {
        var watch = Stopwatch.StartNew();
        try
        {
            var (a, b) = call();
            return (a, b, watch.Elapsed.TotalMilliseconds);
        }
        catch (NotImplementedException)
        {
            return (NotWritten, NotWritten, watch.Elapsed.TotalMilliseconds);
        }
    }

    private static string Str(object? value) => Convert.ToString(value, CultureInfo.InvariantCulture) ?? "";

    private static int Report(int part, object? value, object? expected, double ms, bool check)
    {
        Console.WriteLine($"== Part {part}");
        if (ReferenceEquals(value, Skipped))
        {
            Console.WriteLine("(skipped slow part; rerun with --slow)\n");
            Err($"##aoc part={part} status=skipped");
            return 0;
        }
        var msText = ms.ToString("0.0", CultureInfo.InvariantCulture);
        if (value is null && check && expected is not null)
        {
            // an answer is declared, so returning nothing is a regression, not an unwritten part
            Console.WriteLine("=== null\n");
            Err($"Part {part}: wrong answer: got nothing, expected {Str(expected)}");
            Err($"##aoc part={part} status=wrong ms={msText}");
            return 1;
        }
        if (value is null || ReferenceEquals(value, NotWritten))
        {
            Console.WriteLine("(not written yet)\n");
            Err($"##aoc part={part} status=missing");
            return 0;
        }
        Console.WriteLine($"=== {Str(value)}\n");
        if (check && expected is not null && Str(value) != Str(expected))
        {
            Err($"Part {part}: wrong answer: got {Str(value)}, expected {Str(expected)}");
            Err($"##aoc part={part} status=wrong ms={msText}");
            return 1;
        }
        Err($"##aoc part={part} status=ok ms={msText}");
        return 0;
    }

    private static void Err(string message)
    {
        Console.Out.Flush();
        Console.Error.WriteLine(message);
        Console.Error.Flush();
    }
}
