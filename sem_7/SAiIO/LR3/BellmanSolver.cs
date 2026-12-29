namespace LR3;

// Решение задачи распределения ресурсов методом динамического программирования, O(P·Q²) по времени.
public static class BellmanSolver
{
    // Прямой ход: заполнение матриц B и C по уравнению Беллмана.
    public static (int[,] B, int[,] C) ForwardPass(ProblemData problem)
    {
        int pCount = problem.P;
        int qMax = problem.Q;
        int[,] a = problem.A;

        // Строки индексируются с 1 (номер агента), столбцы — с 0 (единицы ресурса).
        int[,] b = new int[pCount + 1, qMax + 1];
        int[,] c = new int[pCount + 1, qMax + 1];

        for (int p = 1; p <= pCount; p++)
        {
            for (int q = 0; q <= qMax; q++)
            {
                if (p == 1)
                {
                    // Случай p = 1: B(1, q) = A(1, q), агент получает все q единиц — C(1, q) = q.
                    b[p, q] = a[p, q];
                    c[p, q] = q;
                }
                else
                {
                    // Случай p ≥ 2: B(p, q) = max_{i=0..q} (A(p, i) + B(p-1, q-i)), C(p, q) — i, дающее максимум.
                    int bestValue = int.MinValue;
                    int bestI = 0;

                    for (int i = 0; i <= q; i++)
                    {
                        int value = a[p, i] + b[p - 1, q - i];
                        if (value > bestValue)
                        {
                            bestValue = value;
                            bestI = i;
                        }
                    }

                    b[p, q] = bestValue;
                    c[p, q] = bestI;
                }
            }
        }

        return (b, c);
    }

    // Обратный ход: восстановление распределения по матрице C.
    public static int[] BackwardPass(int[,] c, int pCount, int qTotal)
    {
        int[] x = new int[pCount + 1];
        int q = qTotal;

        for (int p = pCount; p >= 1; p--)
        {
            x[p] = c[p, q]; // C берётся для текущего p
            q -= x[p];      // вычитается из остатка, p уменьшается только шагом цикла
        }

        return x;
    }

    // Полное решение: прямой ход, затем обратный ход; прибыль = B(P, Q).
    public static Solution Solve(ProblemData problem)
    {
        (int[,] b, int[,] c) = ForwardPass(problem);
        int[] x = BackwardPass(c, problem.P, problem.Q);
        return new Solution(b[problem.P, problem.Q], x, b, c);
    }
}
