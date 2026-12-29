using LR2.Utils;

namespace LR2.Models;

public enum LpStatus
{
    Optimal,

    Infeasible,

    Unbounded,

    IterationLimitReached
}

public sealed class LpSolution
{
    public LpStatus Status { get; set; } = LpStatus.Infeasible;

    public Fraction[] X { get; set; } = [];

    public Fraction ObjectiveValue { get; set; }

    public int[] Basis { get; set; } = [];

    public int Iterations { get; set; }

    public Fraction[,]? CanonicalA { get; set; }

    public Fraction[]? CanonicalB { get; set; }

    public bool IsOptimal => Status == LpStatus.Optimal;

    public bool IsInteger(int originalVariableCount) =>
        X.Take(originalVariableCount).All(v => v.IsInteger);

    public List<int> FractionalIndices(int originalVariableCount) =>
        Enumerable.Range(0, Math.Min(originalVariableCount, X.Length))
            .Where(j => !X[j].IsInteger)
            .ToList();
}
