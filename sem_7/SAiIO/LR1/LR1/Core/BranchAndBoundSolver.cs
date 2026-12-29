using LR1.Models;
using LR1.Utils;

namespace LR1.Core;

/// <summary>
/// Метод ветвей и границ для задачи целочисленного линейного программирования.
/// Алгоритм (шаги 3-5):
///   3. Инициализация: Δ = d⁻, пустой стек
///   4. Основной цикл: извлечение задачи, dual simplex, ветвление
///   5. Завершение: восстановление плана
/// </summary>
public sealed class BranchAndBoundSolver
{
    private const double Eps = 1e-9;
    private readonly Logger _logger;
    private readonly DualSimplexSolver _simplex = new();

    private double[]? _bestSolution;
    private int _bestObjective;

    public BranchAndBoundSolver(Logger logger)
    {
        _logger = logger;
    }

    public (int[]? solution, int objectiveValue, bool feasible) Solve(ProblemData originalProblem)
    {
        // Шаг 1: нормализация
        var normalized = Normalizer.Normalize(originalProblem);

        // Сохраняем ИСХОДНЫЕ коэффициенты для восстановления плана
        // (не нормализованные: после нормализации с < 0 для всех переменных)
        int[] originalC = (int[])originalProblem.C.Clone();

        _logger.Log("=== Шаг 1: Нормализация ===");
        _logger.Log($"  c (нормализованное): [{string.Join(", ", normalized.C)}]");
        _logger.Log($"  d⁻: [{string.Join(", ", normalized.DMinus)}]");
        _logger.Log($"  d+: [{string.Join(", ", normalized.DPlus)}]");

        // Шаг 2: каноническая форма
        var canonical = new CanonicalForm(normalized);

        _logger.Log("=== Шаг 2: Каноническая форма ===");
        _logger.Log($"  Переменных: {canonical.TotalVars}, ограничений: {canonical.TotalConstraints}");

        // Шаг 3: инициализация
        _bestSolution = null;
        _bestObjective = int.MinValue;

        var stack = new Stack<SubProblem>();
        var initialUpperBounds = (double[])canonical.B.Skip(canonical.M).ToArray();
        stack.Push(new SubProblem
        {
            Delta = (double[])canonical.DMinus.Clone(),
            UpperBounds = initialUpperBounds
        });

        _logger.Log("=== Шаг 3: Инициализация ===");
        _logger.Log($"  Начальный Δ: [{string.Join(", ", canonical.DMinus.Select(FormatD))}]");
        _logger.Log("  Стек: 1 задача");

        // Шаг 4: основной цикл
        _logger.Log("=== Шаг 4: Основной цикл ===");

        int totalIterations = 0;
        while (stack.Count > 0)
        {
            totalIterations++;
            _logger.LogIterationStart();

            var sub = stack.Pop();
            _logger.LogStackState(stack.Count);

            // Приведение к канонической форме: α' и b'
            double alphaPrime = Dot(canonical.C, sub.Delta);
            double[] bPrime = ComputeShiftedRhs(canonical, sub);

            _logger.LogCanonicalForm(canonical.TotalVars, canonical.TotalConstraints, bPrime, alphaPrime);

            // Решение двойственным симплекс-методом
            var result = _simplex.Solve(canonical.C, canonical.A, bPrime, canonical.TotalVars, _logger);

            if (!result.IsFeasible || result.Solution == null)
            {
                _logger.LogInfeasible();
                continue;
            }

            _logger.LogOptimalFound(alphaPrime + result.ObjectiveValue, result.Solution);

            double[] shifted = result.Solution;

            // Восстановление плана: x̄ = x' + Δ
            double[] xBar = new double[canonical.TotalVars];
            for (int i = 0; i < canonical.TotalVars; i++)
                xBar[i] = shifted[i] + sub.Delta[i];

            // Проверка целочисленности первых n переменных
            if (IsIntegerVector(xBar, canonical.N))
            {
                // Целочисленный план — обновляем лучший
                double objValue = alphaPrime + result.ObjectiveValue;
                UpdateBestIfNeeded(xBar, objValue, originalC, canonical.N);
            }
            else
            {
                // Дробный план — проверяем границу и ветвим
                double objBound = alphaPrime + result.ObjectiveValue;
                if (_bestSolution != null && objBound <= _bestObjective + Eps)
                {
                    _logger.Log($"  Граница {FormatD(objBound)} <= лучший {_bestObjective}, отсечение");
                    continue;
                }

                int branchVar = SelectBranchingVariable(shifted, canonical.N);
                double branchValue = shifted[branchVar];
                _logger.LogBranching(branchVar, branchValue);

                int floorVal = (int)Math.Floor(branchValue + Eps);
                int ceilVal = (int)Math.Ceiling(branchValue - Eps);

                // Ветка вниз: x'_i ≤ floor(x'_i)
                var lowerSub = new SubProblem
                {
                    Delta = (double[])sub.Delta.Clone(),
                    UpperBounds = (double[])sub.UpperBounds.Clone()
                };
                lowerSub.UpperBounds[branchVar] = floorVal + sub.Delta[branchVar];
                stack.Push(lowerSub);
                _logger.Log($"    Ветка вниз: upperBounds[{branchVar}] = {floorVal + (int)sub.Delta[branchVar]}");

                // Ветка вверх: x'_i ≥ ceil(x'_i)
                var upperSub = new SubProblem
                {
                    Delta = (double[])sub.Delta.Clone(),
                    UpperBounds = (double[])sub.UpperBounds.Clone()
                };
                upperSub.Delta[branchVar] += ceilVal;
                stack.Push(upperSub);
                _logger.Log($"    Ветка вверх: Δ[{branchVar}] = {FormatD(upperSub.Delta[branchVar])}");
            }
        }

        _logger.LogStackEmpty();
        _logger.Log("=== Шаг 5: Завершение ===");

        // Шаг 5: восстановление плана
        if (_bestSolution == null)
        {
            _logger.LogFinalResult(null, 0, false);
            return (null, 0, false);
        }

        // Восстановление: x_i = x*_i если originalC_i < 0, иначе x_i = -x*_i
        int[] restored = new int[originalProblem.N];
        for (int i = 0; i < originalProblem.N; i++)
        {
            restored[i] = originalC[i] < 0
                ? (int)Math.Round(_bestSolution[i])
                : -(int)Math.Round(_bestSolution[i]);
        }

        int finalObj = 0;
        for (int i = 0; i < originalProblem.N; i++)
            finalObj += originalProblem.C[i] * restored[i];

        _logger.LogFinalResult(restored, finalObj, true);
        return (restored, finalObj, true);
    }

    private void UpdateBestIfNeeded(double[] xBar, double objValue, int[] originalC, int n)
    {
        int intObj = (int)Math.Round(objValue);
        if (_bestSolution == null || intObj > _bestObjective)
        {
            _bestObjective = intObj;
            _bestSolution = new double[xBar.Length];
            Array.Copy(xBar, _bestSolution, xBar.Length);
            _logger.LogBestUpdate(
                Enumerable.Range(0, n).Select(i => originalC[i] < 0 ? xBar[i] : -xBar[i]).ToArray(),
                objValue);
        }
    }

    private static double[] ComputeShiftedRhs(CanonicalForm canonical, SubProblem sub)
    {
        int m = canonical.M;
        int n = canonical.N;
        int totalConstraints = canonical.TotalConstraints;
        int totalVars = canonical.TotalVars;

        double[] bPrime = new double[totalConstraints];

        // b' = B - A * Δ
        for (int i = 0; i < totalConstraints; i++)
        {
            double sum = 0;
            for (int j = 0; j < totalVars; j++)
                sum += canonical.A[i, j] * sub.Delta[j];
            bPrime[i] = canonical.B[i] - sum;
        }

        // Коррекция строк верхних границ: b'[m+i] = upperBounds[i] - Δ[i]
        for (int i = 0; i < n; i++)
            bPrime[m + i] = sub.UpperBounds[i] - sub.Delta[i];

        return bPrime;
    }

    private static int SelectBranchingVariable(double[] solution, int n)
    {
        // Выбрать самую дробную среди первых n переменных
        int best = -1;
        double bestFrac = 0;
        for (int i = 0; i < n; i++)
        {
            double frac = Math.Abs(solution[i] - Math.Round(solution[i]));
            if (frac > bestFrac + Eps)
            {
                bestFrac = frac;
                best = i;
            }
        }
        return best;
    }

    private static bool IsIntegerVector(double[] v, int count)
    {
        for (int i = 0; i < count; i++)
        {
            if (Math.Abs(v[i] - Math.Round(v[i])) > Eps)
                return false;
        }
        return true;
    }

    private static double Dot(double[] a, double[] b)
    {
        double sum = 0;
        int len = Math.Min(a.Length, b.Length);
        for (int i = 0; i < len; i++)
            sum += a[i] * b[i];
        return sum;
    }

    private static string FormatD(double v)
    {
        if (Math.Abs(v - Math.Round(v)) < 1e-9)
            return ((int)Math.Round(v)).ToString();
        return v.ToString("F4");
    }

    public sealed class SubProblem
    {
        public double[] Delta { get; init; } = [];
        public double[] UpperBounds { get; init; } = [];
    }
}
