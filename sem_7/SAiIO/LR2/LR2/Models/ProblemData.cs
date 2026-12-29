using LR2.Utils;

namespace LR2.Models;

public sealed class ProblemData
{
    public int N { get; set; }

    public int M { get; set; }

    public int[] C { get; set; } = [];

    public int[,] A { get; set; } = new int[0, 0];

    public int[] B { get; set; } = [];

    public SolveMode Mode { get; set; } = SolveMode.SingleCut;

    public Fraction[]? ReadySolution { get; set; }

    public int[]? ReadyBasis { get; set; }

    public ProblemData Clone()
    {
        var clone = new ProblemData
        {
            N = N,
            M = M,
            C = (int[])C.Clone(),
            B = (int[])B.Clone(),
            Mode = Mode,
            ReadySolution = ReadySolution is null ? null : (Fraction[])ReadySolution.Clone(),
            ReadyBasis = ReadyBasis is null ? null : (int[])ReadyBasis.Clone()
        };
        clone.A = (int[,])A.Clone();
        return clone;
    }
}

public enum SolveMode
{
    SingleCut,

    Full
}
