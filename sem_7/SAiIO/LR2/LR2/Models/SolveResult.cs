using LR2.Utils;

namespace LR2.Models;

public enum SolveOutcome
{
    IntegerOptimal,

    CutGenerated,

    InfeasibleOrUnbounded,

    IterationLimitReached
}

public sealed class SolveResult
{
    public SolveOutcome Outcome { get; set; }

    public Fraction[]? Solution { get; set; }

    public Fraction ObjectiveValue { get; set; }

    public GomoryCut? Cut { get; set; }

    public List<GomoryCut> Cuts { get; } = [];

    public LpSolution? LpSolution { get; set; }

    public int Iterations { get; set; }

    public int SimplexIterations { get; set; }

    public int OriginalVariableCount { get; set; }

    public const string InfeasibleOrUnboundedMessage =
        "задача (DP) несовместна или её целевая функция неограничена сверху на множестве допустимых планов";

    public bool IsIntegerPlan => Outcome == SolveOutcome.IntegerOptimal && Solution is not null;
}
