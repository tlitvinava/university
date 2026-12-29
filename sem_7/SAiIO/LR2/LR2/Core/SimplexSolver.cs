using LR2.Models;
using LR2.Utils;

namespace LR2.Core;

public sealed class SimplexSolver
{
    public const int DefaultMaxIterations = 2000;

    private const int MaxColumns = 512;

    private readonly Logger? _logger;
    private readonly int _maxIterations;

    public SimplexSolver(Logger? logger = null, int maxIterations = DefaultMaxIterations)
    {
        _logger = logger;
        _maxIterations = Math.Max(1, maxIterations);
    }

    public LpSolution Solve(int n, int m, Fraction[] c, Fraction[,] a, Fraction[] b)
    {
        if (c.Length != n)
            throw new ArgumentException($"Длина вектора c ({c.Length}) не равна n ({n})");
        if (b.Length != m)
            throw new ArgumentException($"Длина вектора b ({b.Length}) не равна m ({m})");
        if (a.GetLength(0) != m || a.GetLength(1) != n)
            throw new ArgumentException($"Матрица A имеет размер {a.GetLength(0)}x{a.GetLength(1)}, ожидалось {m}x{n}");
        if (n + m > MaxColumns)
            throw new ArgumentException($"Слишком много столбцов ({n + m}), поддерживается не более {MaxColumns}");

        _logger?.LogSimplexStart(n, m, n + m);

        // Столбцы 0..n-1 — исходные переменные, n..n+m-1 — искусственные.
        int nCols = n + m;
        int rhs = nCols;                       // столбец правой части
        var table = Matrix.Zero(m, nCols + 1);
        var basis = new int[m];
        var colVar = new int[nCols];
        for (int j = 0; j < n; j++)
            colVar[j] = j;
        for (int j = n; j < nCols; j++)
            colVar[j] = -1;                    // -1 — искусственная переменная

        for (int i = 0; i < m; i++)
        {
            bool flip = b[i].IsNegative;
            if (flip)
            {
                _logger?.LogRowSignFlipped(i + 1);
                for (int j = 0; j < n; j++)
                    table[i, j] = -a[i, j];
                table[i, rhs] = -b[i];
            }
            else
            {
                for (int j = 0; j < n; j++)
                    table[i, j] = a[i, j];
                table[i, rhs] = b[i];
            }

            table[i, n + i] = Fraction.One;     // искусственная переменная a_i
            basis[i] = n + i;
        }

        _logger?.LogInitialBasis();

        int iterations = 0;
        bool useBland = false;
        int blandAfter = 50 + 10 * nCols;

        // ---------------- Фаза 1: минимизация суммы искусственных переменных ----------------
        _logger?.LogPhaseOneStart();
        Fraction[] row0;
        while (true)
        {
            if (iterations >= _maxIterations)
            {
                _logger?.LogIterationLimit(_maxIterations);
                return new LpSolution { Status = LpStatus.IterationLimitReached, Iterations = iterations };
            }

            // Каноническая строка целевой функции: row0 = sum_i c'_B(i) * row_i
            row0 = BuildObjectiveRow(table, basis, colVar, n, c, phaseOne: true);
            int entering = ChooseEntering(row0, colVar, n, phaseOne: true, c, useBland);
            if (entering < 0)
                break;

            int leaving = ChooseLeaving(table, basis, rhs, entering, useBland);
            if (leaving < 0)
            {
                // Искусственные ограничены снизу нулём, поэтому w неограничен снизу только при некорректных данных
                _logger?.LogInfeasible();
                return new LpSolution { Status = LpStatus.Infeasible, Iterations = iterations };
            }

            _logger?.LogIterationStart();
            _logger?.LogEnteringVariable(entering + 1, ColumnName(entering, colVar, n), ReducedCost(row0, entering, colVar, n, phaseOne: true, c));
            _logger?.LogLeavingVariable(leaving + 1, ColumnName(basis[leaving], colVar, n), table[leaving, rhs] / table[leaving, entering]);
            _logger?.LogPivot(leaving + 1, entering + 1);
            Pivot(table, basis, leaving, entering);

            iterations++;
            if (!useBland && iterations > blandAfter)
            {
                useBland = true;
                _logger?.Log("  Переход на правило Блэнда (выбор входящего по наименьшему индексу) для исключения зацикливания");
            }
        }

        // Значение w = сумма искусственных переменных = -RHS строки целевой функции
        Fraction w = row0[rhs] * Fraction.MinusOne;
        _logger?.LogPhaseOneResult(w);
        if (!w.IsZero)
        {
            _logger?.LogInfeasible();
            return new LpSolution { Status = LpStatus.Infeasible, Iterations = iterations };
        }

        // Искусственные не должны оставаться в базисе; строка (0 = 0) избыточна и остаётся с нулём
        for (int i = 0; i < m; i++)
        {
            if (colVar[basis[i]] >= 0)
                continue;

            int column = -1;
            for (int j = 0; j < n && column < 0; j++)
            {
                if (!table[i, j].IsZero)
                    column = j;
            }

            if (column < 0)
            {
                _logger?.LogRedundantRow(i + 1);
                continue;
            }

            // Базисное значение 0 при ненулевом опорном элементе — допустимость сохраняется
            Pivot(table, basis, i, column);
            _logger?.LogArtificialReplaced(i + 1, column + 1);
        }

        // ---------------- Фаза 2: максимизация c^T x ----------------
        _logger?.LogPhaseTwoStart();
        while (true)
        {
            if (iterations >= _maxIterations)
            {
                _logger?.LogIterationLimit(_maxIterations);
                return new LpSolution { Status = LpStatus.IterationLimitReached, Iterations = iterations };
            }

            Fraction[] objectiveRow = BuildObjectiveRow(table, basis, colVar, n, c, phaseOne: false);
            int entering = ChooseEntering(objectiveRow, colVar, n, phaseOne: false, c, useBland);
            if (entering < 0)
                break;

            int leaving = ChooseLeaving(table, basis, rhs, entering, useBland);
            if (leaving < 0)
            {
                _logger?.LogUnbounded();
                return new LpSolution { Status = LpStatus.Unbounded, Iterations = iterations };
            }

            _logger?.LogIterationStart();
            _logger?.LogEnteringVariable(entering + 1, ColumnName(entering, colVar, n), ReducedCost(objectiveRow, entering, colVar, n, phaseOne: false, c));
            _logger?.LogLeavingVariable(leaving + 1, ColumnName(basis[leaving], colVar, n), table[leaving, rhs] / table[leaving, entering]);
            _logger?.LogPivot(leaving + 1, entering + 1);
            Pivot(table, basis, leaving, entering);

            iterations++;
            if (!useBland && iterations > blandAfter)
            {
                useBland = true;
                _logger?.Log("  Переход на правило Блэнда (выбор входящего по наименьшему индексу) для исключения зацикливания");
            }
        }

        // ---------------- Извлечение решения ----------------
        var x = Matrix.ZeroVector(n);
        var basisVars = new List<int>();
        var basisRows = new List<int>();
        for (int i = 0; i < m; i++)
        {
            int v = colVar[basis[i]];
            if (v < 0)
                continue;                       // искусственная переменная: в план не входит
            x[v] = table[i, rhs];
            basisVars.Add(v);
            basisRows.Add(i);
        }

        if (x.Any(v => v.IsNegative))
        {
            _logger?.LogInfeasible();
            return new LpSolution { Status = LpStatus.Infeasible, Iterations = iterations };
        }

        // Каноническая система строк базисных переменных — для линейно зависимых ограничений
        var canonicalA = Matrix.Zero(basisRows.Count, n);
        var canonicalB = Matrix.ZeroVector(basisRows.Count);
        for (int i = 0; i < basisRows.Count; i++)
        {
            int row = basisRows[i];
            for (int j = 0; j < n; j++)
                canonicalA[i, j] = table[row, j];
            canonicalB[i] = table[row, rhs];
        }

        Fraction objective = Matrix.Dot(c, x);
        _logger?.LogOptimalPlan(objective, x);

        return new LpSolution
        {
            Status = LpStatus.Optimal,
            X = x,
            ObjectiveValue = objective,
            Basis = basisVars.ToArray(),
            Iterations = iterations,
            CanonicalA = canonicalA,
            CanonicalB = canonicalB
        };
    }

    public LpSolution Solve(FractionProblem problem) =>
        Solve(problem.N, problem.M, problem.C, problem.A, problem.B);

    private static Fraction[] BuildObjectiveRow(Fraction[,] table, int[] basis, int[] colVar, int n,
                                                 Fraction[] c, bool phaseOne)
    {
        int m = table.GetLength(0);
        int width = table.GetLength(1);
        var row0 = Matrix.ZeroVector(width);

        for (int i = 0; i < m; i++)
        {
            int v = colVar[basis[i]];
            Fraction weight;
            if (phaseOne)
                weight = v < 0 ? Fraction.MinusOne : Fraction.Zero;
            else
                weight = v < 0 ? Fraction.Zero : c[v];

            if (weight.IsZero)
                continue;

            for (int j = 0; j < width; j++)
                row0[j] += weight * table[i, j];
        }

        return row0;
    }

    private static Fraction ObjectiveCoefficient(int col, int n, bool phaseOne, Fraction[] c) =>
        col < n ? (phaseOne ? Fraction.Zero : c[col])
                : (phaseOne ? Fraction.MinusOne : Fraction.Zero);

    private static Fraction ReducedCost(Fraction[] row0, int col, int[] colVar, int n, bool phaseOne, Fraction[] c) =>
        ObjectiveCoefficient(col, n, phaseOne, c) - row0[col];

    private static int ChooseEntering(Fraction[] row0, int[] colVar, int n, bool phaseOne, Fraction[] c, bool useBland)
    {
        int limit = phaseOne ? row0.Length - 1 : n;
        Fraction best = Fraction.Zero;
        int bestCol = -1;

        for (int j = 0; j < limit; j++)
        {
            Fraction d = ReducedCost(row0, j, colVar, n, phaseOne, c);
            if (!(d > Fraction.Zero))
                continue;

            if (useBland)
                return j;

            if (d > best)
            {
                best = d;
                bestCol = j;
            }
        }

        return bestCol;
    }

    private static int ChooseLeaving(Fraction[,] table, int[] basis, int rhs, int entering, bool useBland)
    {
        int m = table.GetLength(0);
        Fraction best = Fraction.Zero;
        Fraction bestPivot = Fraction.Zero;
        int bestRow = -1;

        for (int i = 0; i < m; i++)
        {
            Fraction a = table[i, entering];
            if (!(a > Fraction.Zero))
                continue;

            Fraction ratio = table[i, rhs] / a;
            if (bestRow < 0 || ratio < best || (!useBland && ratio == best && a > bestPivot))
            {
                best = ratio;
                bestPivot = a;
                bestRow = i;
            }
        }

        return bestRow;
    }

    private static void Pivot(Fraction[,] table, int[] basis, int pivotRow, int pivotCol)
    {
        int m = table.GetLength(0);
        int width = table.GetLength(1);

        Fraction pivot = table[pivotRow, pivotCol];
        for (int j = 0; j < width; j++)
            table[pivotRow, j] /= pivot;

        for (int i = 0; i < m; i++)
        {
            if (i == pivotRow)
                continue;
            Fraction factor = table[i, pivotCol];
            if (factor.IsZero)
                continue;
            for (int j = 0; j < width; j++)
                table[i, j] -= factor * table[pivotRow, j];
        }

        basis[pivotRow] = pivotCol;
    }

    private static string ColumnName(int col, int[] colVar, int n) =>
        colVar[col] < 0 ? $"a{col - n + 1}" : $"x{colVar[col] + 1}";
}
