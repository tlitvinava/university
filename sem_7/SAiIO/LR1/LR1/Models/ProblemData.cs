namespace LR1.Models;

/// <summary>
/// Входные данные задачи целочисленного линейного программирования.
/// c^T x -> max, A*x <= b, d- <= x <= d+, x in Z^n
/// </summary>
public sealed class ProblemData
{
    public int N { get; set; }
    public int M { get; set; }
    public int[] C { get; set; } = [];
    public int[,] A { get; set; } = new int[0, 0];
    public int[] B { get; set; } = [];
    public int[] DMinus { get; set; } = [];
    public int[] DPlus { get; set; } = [];

    public ProblemData Clone()
    {
        var clone = new ProblemData
        {
            N = N,
            M = M,
            C = (int[])C.Clone(),
            B = (int[])B.Clone(),
            DMinus = (int[])DMinus.Clone(),
            DPlus = (int[])DPlus.Clone(),
        };
        clone.A = (int[,])A.Clone();
        return clone;
    }
}
