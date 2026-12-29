using LR1.Utils;

namespace LR1.Core;

/// <summary>
/// Двойственный симплекс-метод для задачи:
///   maximize c^T x,  Ax = b,  x >= 0
/// Начальный базис: slack-переменные (столбцы n..2n+m-1).
/// Поддерживает начальный_dual_допустимый_план (c <= 0).
/// </summary>
public sealed class DualSimplexSolver
{
    private const double Eps = 1e-9;
    private const int MaxIterations = 1000;

    public sealed class Result
    {
        public bool IsFeasible { get; init; }
        public double ObjectiveValue { get; init; }
        public double[]? Solution { get; init; }
    }

    public Result Solve(double[] c, double[,] a, double[] b, int totalVars, Logger? logger = null)
    {
        int rows = a.GetLength(0);
        int cols = a.GetLength(1);

        // Таблица: строка 0 = objective, строки 1..rows = ограничения
        double[,] tableau = new double[rows + 1, cols + 1];

        // Заполнение objective row: [-c₀, ..., -c_{cols-1} | α' = 0]
        // (α' = c^T * delta передаётся через b, поэтому здесь 0)
        for (int j = 0; j < cols; j++)
            tableau[0, j] = -c[j];
        tableau[0, cols] = 0;

        // Заполнение строк ограничений: [A | b]
        for (int i = 0; i < rows; i++)
        {
            for (int j = 0; j < cols; j++)
                tableau[i + 1, j] = a[i, j];
            tableau[i + 1, cols] = b[i];
        }

        // Начальный базис: slack-переменные (столбцы n..2n+m-1)
        int n = cols - b.Length; // n = totalVars - (m+n) ??? нет
        // Начальный базис: просто индексы столбцов slack-переменных.
        // Slack-переменные — это последние (rows) столбцов, то есть столбцы (cols - rows)..cols-1.
        int[] basis = new int[rows];
        for (int i = 0; i < rows; i++)
            basis[i] = cols - rows + i;

        for (int iter = 0; iter < MaxIterations; iter++)
        {
            // Шаг 1: найти выходящую переменную (самый отрицательный b[i])
            int leaveRow = -1;
            double minVal = -Eps;
            for (int i = 1; i <= rows; i++)
            {
                if (tableau[i, cols] < minVal)
                {
                    minVal = tableau[i, cols];
                    leaveRow = i;
                }
            }

            // Все b[i] >= 0 — оптимальный план найден
            if (leaveRow == -1)
            {
                return ExtractResult(tableau, basis, cols, rows);
            }

            logger?.LogLeavingVariable(leaveRow - 1, tableau[leaveRow, cols]);

            // Шаг 2: найти входящую переменную (тест отношения)
            int enterCol = -1;
            double minRatio = double.MaxValue;

            for (int j = 0; j < cols; j++)
            {
                if (tableau[leaveRow, j] < -Eps)
                {
                    double ratio = Math.Abs(tableau[0, j] / tableau[leaveRow, j]);
                    if (ratio < minRatio - Eps)
                    {
                        minRatio = ratio;
                        enterCol = j;
                    }
                }
            }

            if (enterCol == -1)
            {
                logger?.LogInfeasible();
                return new Result { IsFeasible = false };
            }

            logger?.LogEnteringVariable(enterCol, minRatio);
            logger?.LogPivot(leaveRow - 1, enterCol);

            // Шаг 3: пивот
            Pivot(tableau, leaveRow, enterCol, rows, cols);
            basis[leaveRow - 1] = enterCol;
        }

        logger?.Log("Достигнут лимит итераций симплекс-метода");
        return new Result { IsFeasible = false };
    }

    private static void Pivot(double[,] tableau, int pivotRow, int pivotCol, int rows, int cols)
    {
        double pivot = tableau[pivotRow, pivotCol];
        for (int j = 0; j <= cols; j++)
            tableau[pivotRow, j] /= pivot;

        for (int i = 0; i <= rows; i++)
        {
            if (i == pivotRow) continue;
            double factor = tableau[i, pivotCol];
            if (Math.Abs(factor) < Eps) continue;
            for (int j = 0; j <= cols; j++)
                tableau[i, j] -= factor * tableau[pivotRow, j];
        }
    }

    private static Result ExtractResult(double[,] tableau, int[] basis, int cols, int rows)
    {
        double[] solution = new double[cols];
        for (int i = 0; i < rows; i++)
            solution[basis[i]] = tableau[i + 1, cols];

        return new Result
        {
            IsFeasible = true,
            ObjectiveValue = tableau[0, cols],
            Solution = solution
        };
    }
}
