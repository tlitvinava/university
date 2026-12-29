using LR2.Models;
using LR2.Utils;

namespace LR2.Core;

public static class GomoryCutBuilder
{
    public static GomoryCut Build(Fraction[,] a, Fraction[] b, Fraction[] x, int[] basis,
                                 int integerVariables = -1, Logger? logger = null)
    {
        int m = a.GetLength(0);
        int n = a.GetLength(1);
        int integerCount = integerVariables < 0 ? n : Math.Min(integerVariables, n);

        if (x.Length != n)
            throw new ArgumentException($"Длина плана ({x.Length}) не равна числу переменных ({n})");
        if (b.Length != m)
            throw new ArgumentException($"Длина вектора b ({b.Length}) не равна числу ограничений ({m})");
        if (basis.Length == 0)
            throw new ArgumentException("Базис пуст: отсечение Гомори построить невозможно");
        if (basis.Length != m)
            throw new ArgumentException(
                $"Число базисных переменных ({basis.Length}) не равно числу ограничений ({m}): " +
                "матрица A должна иметь полный строчный ранг");

        ValidateBasis(basis, n);

        // Базис сортируется по возрастанию, чтобы позиция k и отсечение были однозначными
        int[] ordered = (int[])basis.Clone();
        Array.Sort(ordered);

        int[] permutation = ordered.Select(v => Array.IndexOf(basis, v)).ToArray();
        Fraction[,] system = permutation.SequenceEqual(Enumerable.Range(0, m))
            ? a
            : Matrix.SelectRows(a, permutation);
        Fraction[] rhsVector = permutation.Select(i => b[i]).ToArray();

        if (!ordered.SequenceEqual(basis))
            logger?.LogBasisNormalized(ordered);

        // ---------------- Шаг 5: выбор дробной компоненты ----------------
        // Кандидат только среди переменных, подлежащих целочисленности (slack непрерывны)
        int index = -1;
        for (int j = 0; j < integerCount; j++)
        {
            if (!x[j].IsInteger)
            {
                index = j;
                break;                            // берём дробную компоненту с наименьшим индексом
            }
        }

        if (index < 0)
            throw new InvalidOperationException(
                "Среди целочисленных переменных дробных компонент нет — отсечение Гомори не требуется");

        int position = Array.IndexOf(ordered, index);
        if (position < 0)
            throw new InvalidOperationException(
                $"Дробная компонента x{index + 1} не является базисной: небазисные переменные в оптимальном плане равны нулю");

        logger?.LogFractionalChoice(index, position + 1, x[index]);

        // ---------------- Шаг 6: разбиение матрицы на базисную и небазисную части ----------------
        var basisSet = new HashSet<int>(ordered);
        int[] nonBasic = Enumerable.Range(0, n).Where(j => !basisSet.Contains(j)).ToArray();
        Fraction[,] aB = Matrix.SelectColumns(system, ordered);
        Fraction[,] aN = Matrix.SelectColumns(system, nonBasic);
        logger?.LogSplit(ordered, aB, nonBasic, aN);

        // ---------------- Шаг 7: обращение базисной матрицы ----------------
        Fraction[,] inverse = Matrix.Inverse(aB);
        if (!Matrix.AreEqual(Matrix.Multiply(inverse, aB), Matrix.Identity(ordered.Length)))
            throw new InvalidOperationException("Проверка A_B^(−1) A_B = I не выполнена: базис некорректен");
        logger?.LogInverse(inverse);

        // ---------------- Шаг 8: произведение A_B^(−1) A_N и выбор k-й строки ----------------
        Fraction[,] transformed = Matrix.Multiply(inverse, aN);
        Fraction[] row = Matrix.Row(transformed, position);
        logger?.LogTransformed(transformed, position + 1);

        // Проверка согласованности базиса: (A_B^(−1) b)_k = x̄_{j_k} в точке x̄
        Fraction[] inverseB = Matrix.Multiply(inverse, rhsVector);
        if (inverseB[position] != x[index])
            throw new InvalidOperationException(
                $"План не соответствует базису: (A_B^(−1) b)[{position + 1}] = {F.Num(inverseB[position])} " +
                $"отличается от x{index + 1} = {F.Num(x[index])}");

        // План должен быть допустимым: A x̄ = b.
        Fraction[] residual = Matrix.Multiply(system, x);
        for (int i = 0; i < m; i++)
        {
            if (residual[i] == rhsVector[i])
                continue;
            throw new InvalidOperationException(
                $"План не является допустимым: (A x̄)_" + $"{i + 1} = {F.Num(residual[i])} вместо {F.Num(rhsVector[i])}");
        }

        Fraction[] nonBasicValues = nonBasic.Select(j => x[j]).ToArray();

        // ---------------- Шаг 9: дробные части элементов строки ----------------
        Fraction[] fracParts = row.Select(value => value.FracPart).ToArray();
        logger?.LogFracParts(fracParts);

        // ---------------- Шаги 10-11: формирование отсечения ----------------
        var coefficients = Matrix.ZeroVector(n + 1);
        for (int j = 0; j < nonBasic.Length; j++)
            coefficients[nonBasic[j]] = fracParts[j];
        coefficients[n] = Fraction.MinusOne;     // новая переменная s >= 0 входит с коэффициентом -1

        Fraction rhs = x[index].FracPart;

        // Отсечение должно отсекать текущую точку: при x̄_N = 0 левая часть равна 0.
        Fraction lhs = Matrix.Dot(fracParts, nonBasicValues);
        if (!(lhs < rhs))
            throw new InvalidOperationException("Построенное отсечение не отсекает текущую точку — оно некорректно");
        logger?.LogCutViolatesCurrentPoint(lhs, rhs);

        var cut = new GomoryCut
        {
            VariableIndex = index,
            PositionInBasis = position + 1,
            VariableValue = x[index],
            RightHandSide = rhs,
            Coefficients = coefficients,
            Basis = ordered,
            NonBasic = nonBasic,
            BasisInverse = inverse,
            Transformed = transformed,
            Row = row,
            RowFractionalParts = fracParts
        };

        logger?.LogCutEquation(n, coefficients, rhs, cut.SlackNumber(n));
        logger?.LogCutVector(coefficients);
        logger?.LogCutRhs(rhs);

        return cut;
    }

    public static GomoryCut Build(FractionProblem problem, LpSolution lp, Logger? logger = null)
    {
        int[] basis = (int[])lp.Basis.Clone();
        Array.Sort(basis);
        return Build(problem.A, problem.B, lp.X, basis, problem.OriginalVariableCount, logger);
    }

    private static void ValidateBasis(int[] basis, int n)
    {
        for (int k = 0; k < basis.Length; k++)
        {
            if (basis[k] < 0 || basis[k] >= n)
                throw new ArgumentException($"Базисный индекс {basis[k] + 1} вне диапазона 1..{n}");
            if (k > 0 && basis[k] == basis[k - 1])
                throw new ArgumentException($"Базисный индекс {basis[k] + 1} повторяется");
        }
    }
}
