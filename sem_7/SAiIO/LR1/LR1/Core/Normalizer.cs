using LR1.Models;

namespace LR1.Core;

/// <summary>
/// Шаг 1: нормализация целевой функции — приведение c к виду c ≤ 0.
/// Для каждого i, где c[i] > 0: замена x_i = -y_i, что влечёт
/// изменение знака столбца A[*][i], смену знаков и обмен местами d-[i] и d+[i].
/// </summary>
public static class Normalizer
{
    public static ProblemData Normalize(ProblemData problem)
    {
        var p = problem.Clone();

        for (int i = 0; i < p.N; i++)
        {
            if (p.C[i] <= 0) continue;

            p.C[i] = -p.C[i];

            for (int j = 0; j < p.M; j++)
                p.A[j, i] = -p.A[j, i];

            // d-[i] = -d-[i], d+[i] = -d+[i], затем swap
            (p.DMinus[i], p.DPlus[i]) = (-p.DPlus[i], -p.DMinus[i]);
        }

        return p;
    }
}
