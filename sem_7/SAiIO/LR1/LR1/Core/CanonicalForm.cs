using LR1.Models;

namespace LR1.Core;

/// <summary>
/// Шаг 2: приведение задачи к канонической форме.
/// Вводятся slack-переменные для верхних границ (s) и ограничений (t).
/// Переменные: x = (x̄₁..x̄ₙ, s₁..sₙ, t₁..tₘ)
/// A_canon = [[Ā, 0, Iₘ], [Iₙ, Iₙ, 0]]
/// b_canon = [b̄, d+]
/// c_canon = [c̄, 0, ..., 0]
/// d-_canon = [d̄⁻, 0, ..., 0]
/// </summary>
public sealed class CanonicalForm
{
    public int N { get; }
    public int M { get; }
    public int TotalVars => 2 * N + M;
    public int TotalConstraints => M + N;

    public double[] C { get; }
    public double[,] A { get; }
    public double[] B { get; }
    public double[] DMinus { get; }

    public CanonicalForm(ProblemData problem)
    {
        N = problem.N;
        M = problem.M;
        int totalVars = TotalVars;
        int totalConstraints = TotalConstraints;

        C = new double[totalVars];
        for (int i = 0; i < N; i++)
            C[i] = problem.C[i];

        A = new double[totalConstraints, totalVars];

        // Первые m строк: [Ā, 0, Iₘ]
        for (int j = 0; j < M; j++)
        {
            for (int i = 0; i < N; i++)
                A[j, i] = problem.A[j, i];
            A[j, 2 * N + j] = 1.0;
        }

        // Следующие n строк: [Iₙ, Iₙ, 0]
        for (int i = 0; i < N; i++)
        {
            A[M + i, i] = 1.0;
            A[M + i, N + i] = 1.0;
        }

        B = new double[totalConstraints];
        for (int j = 0; j < M; j++)
            B[j] = problem.B[j];
        for (int i = 0; i < N; i++)
            B[M + i] = problem.DPlus[i];

        DMinus = new double[totalVars];
        for (int i = 0; i < N; i++)
            DMinus[i] = problem.DMinus[i];
    }
}
