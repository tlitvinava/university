using LR2.Utils;

namespace LR2.Models;

public sealed class FractionProblem
{
    public int N { get; }

    public int M { get; }

    public int OriginalVariableCount { get; }

    public Fraction[] C { get; }

    public Fraction[,] A { get; }

    public Fraction[] B { get; }

    public FractionProblem(int n, int m, Fraction[] c, Fraction[,] a, Fraction[] b, int originalVariableCount)
    {
        if (a.GetLength(0) != m || a.GetLength(1) != n)
            throw new ArgumentException($"Матрица A имеет размер {a.GetLength(0)}x{a.GetLength(1)}, ожидалось {m}x{n}");
        if (c.Length != n)
            throw new ArgumentException($"Длина вектора c ({c.Length}) не равна n ({n})");
        if (b.Length != m)
            throw new ArgumentException($"Длина вектора b ({b.Length}) не равна m ({m})");
        if (originalVariableCount < 0 || originalVariableCount > n)
            throw new ArgumentException($"Число исходных переменных {originalVariableCount} вне диапазона 0..{n}");

        N = n;
        M = m;
        C = c;
        A = a;
        B = b;
        OriginalVariableCount = originalVariableCount;
    }

    public static FractionProblem FromProblem(ProblemData problem)
    {
        Fraction[,] a = Matrix.FromInts(problem.A);
        return new FractionProblem(problem.N, problem.M, Matrix.FromInts(problem.C), a, Matrix.FromInts(problem.B), problem.N);
    }

    public FractionProblem WithCut(GomoryCut cut)
    {
        int n = N + 1;
        int m = M + 1;

        Fraction[] c = Matrix.ZeroVector(n);
        Array.Copy(C, c, N);

        Fraction[,] a = Matrix.Zero(m, n);
        for (int i = 0; i < M; i++)
            for (int j = 0; j < N; j++)
                a[i, j] = A[i, j];

        // Новое ограничение — коэффициенты отсечения; последний из них равен -1 (переменная s)
        for (int j = 0; j <= N; j++)
            a[M, j] = cut.Coefficients[j];

        Fraction[] b = Matrix.ZeroVector(m);
        Array.Copy(B, b, M);
        b[M] = cut.RightHandSide;

        return new FractionProblem(n, m, c, a, b, OriginalVariableCount);
    }
}
