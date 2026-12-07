namespace AoC;

/// <summary>
/// The expected answer: one value on Part1/Part2, two on Solve.
/// Compared by invariant-culture string form, so 1234 matches "1234".
/// </summary>
[AttributeUsage(AttributeTargets.Method)]
public sealed class AnswerAttribute(params object[] expected) : Attribute
{
    public object[] Expected { get; } = expected;
}

/// <summary>Skip this part unless --slow (or --test) is given.</summary>
[AttributeUsage(AttributeTargets.Method)]
public sealed class SlowAttribute : Attribute;
