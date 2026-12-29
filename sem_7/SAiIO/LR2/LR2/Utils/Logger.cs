using System.Text;

namespace LR2.Utils;

public sealed class Logger
{
    private readonly StringBuilder _sb = new();
    private int _iteration;

    public void Log(string message) => _sb.AppendLine(message);

    public void LogLine() => _sb.AppendLine();

    // ---------- Шаги алгоритма ТЗ ----------

    public void LogStep1() => Log("=== Шаг 1: Решение ЛП-релаксации симплекс-методом ===");

    public void LogReadySolutionUsed() =>
        Log("=== Шаг 1: используется готовое решение ЛП-релаксации из входных данных ===");

    public void LogStep2() => Log("=== Шаг 2: Проверка статуса решения ЛП ===");

    public void LogStep3() => Log("=== Шаг 3: Проверка целочисленности плана ===");

    public void LogStep4() => Log("=== Шаги 4-11: Построение отсекающего ограничения Гомори ===");

    // ---------- Симплекс-метод ----------

    public void LogSimplexStart(int n, int m, int columns)
    {
        _iteration = 0;
        Log($"  ЛП-релаксация: c^T x -> max, A x = b, x >= 0; переменных {n}, ограничений {m}");
        Log($"  Столбцов симплекс-таблицы с искусственными переменными: {columns}");
    }

    public void LogRowSignFlipped(int row) => Log($"  Строка {row}: b_i < 0, строка умножена на -1");

    public void LogInitialBasis() => Log("  Начальный базис: искусственные переменные a1, ..., am");

    public void LogPhaseOneStart() => Log("--- Фаза 1: минимизация суммы искусственных переменных ---");

    public void LogPhaseOneResult(Fraction w) => Log(w.IsZero
        ? "  min w = 0, допустимое множество ЛП-релаксации непусто"
        : $"  min w = {F.Num(w)} > 0");

    public void LogPhaseTwoStart() => Log("--- Фаза 2: максимизация c^T x ---");

    public void LogIterationStart()
    {
        _iteration++;
        Log($"  === Итерация {_iteration} симплекс-метода ===");
    }

    public void LogEnteringVariable(int col, string name, Fraction reducedCost) =>
        Log($"  Входящий столбец {col} ({name}): приведённая стоимость {F.Num(reducedCost)} > 0");

    public void LogLeavingVariable(int row, string name, Fraction ratio) =>
        Log($"  Выходящая переменная: строка {row} ({name}), тест отношения: min = {F.Num(ratio)}");

    public void LogPivot(int row, int col) => Log($"  Пивот по элементу ({row}, {col})");

    public void LogArtificialReplaced(int row, int col) =>
        Log($"  Искусственная переменная заменена исходной: строка {row}, столбец {col} (значение 0)");

    public void LogRedundantRow(int row) =>
        Log($"  Строка {row} избыточна (0 = 0): искусственная переменная остаётся в базисе с нулевым значением");

    public void LogUnbounded() => Log("  Входящий столбец не ограничен снизу => задача не ограничена сверху");

    public void LogIterationLimit(int limit) => Log($"  Достигнут лимит итераций симплекс-метода ({limit})");

    public void LogInfeasible() => Log("  Допустимых планов нет: задача несовместна");

    public void LogOptimalPlan(Fraction objective, Fraction[] x) =>
        Log($"  Оптимальный план ЛП-релаксации: z = {F.Num(objective)}, x = {F.Vec(x)}");

    // ---------- Проверка плана и базис ----------

    public void LogStatus(LpStatusName status) => Log($"  Статус симплекс-метода: {status}");

    public void LogPlan(Fraction[] x, Fraction objective) =>
        Log($"  План: x = {F.Vec(x)}, c^T x = {F.Num(objective)}");

    public void LogBasisNormalized(int[] basis) =>
        Log($"  Порядок базисных индексов приведён к возрастанию: B = ({string.Join(", ", basis.Select(v => v + 1))})");

    public void LogIntegerPlan() => Log("  Все компоненты плана целые => план оптимален и для задачи (DP)");

    public void LogFractionalComponents(Fraction[] x, int originalCount)
    {
        var list = new List<string>();
        for (int j = 0; j < originalCount && j < x.Length; j++)
        {
            if (!x[j].IsInteger)
                list.Add($"x{j + 1} = {F.Num(x[j])} (дробная часть {F.Num(x[j].FracPart)})");
        }

        Log(list.Count == 0
            ? "  Дробных компонент нет"
            : "  Дробные компоненты плана: " + string.Join("; ", list));
    }

    // ---------- Шаги 4-11: построение отсечения ----------

    public void LogFractionalChoice(int index, int position, Fraction value) =>
        Log($"  Выбрана дробная компонента x{index + 1} = {F.Num(value)}; индекс {index + 1} базисный, k = {position}");

    public void LogSplit(int[] basis, Fraction[,] aB, int[] nonBasic, Fraction[,] aN)
    {
        Log($"  A_B (столбцы {string.Join(", ", basis.Select(v => v + 1))}) = {F.Mat(aB)}");
        Log($"  x_B = ({string.Join(", ", basis.Select(v => $"x{v + 1}"))})");
        Log($"  A_N (столбцы {string.Join(", ", nonBasic.Select(v => v + 1))}) = {F.Mat(aN)}");
        Log($"  x_N = ({string.Join(", ", nonBasic.Select(v => $"x{v + 1}"))})");
    }

    public void LogInverse(Fraction[,] inverse) => Log($"  A_B^(−1) = {F.Mat(inverse)}");

    public void LogTransformed(Fraction[,] transformed, int position) =>
        Log($"  A_B^(−1) A_N = {F.Mat(transformed)}; берём строку {position}: l = {F.Vec(Matrix.Row(transformed, position - 1))}");

    public void LogFracParts(Fraction[] fracs) => Log($"  Дробные части {{l_j}} = {F.Vec(fracs)}");

    public void LogCutEquation(int originalCount, Fraction[] coefficients, Fraction rhs, int slackNumber) =>
        Log($"  Отсечение: {EquationText(originalCount, coefficients, slackNumber)} = {F.Num(rhs)}");

    public void LogCutVector(Fraction[] coefficients) =>
        Log($"  Вектор коэффициентов при переменных ({coefficients.Length} элементов): {F.Vec(coefficients)}");

    public void LogCutRhs(Fraction rhs) => Log($"  Свободный член: {F.Num(rhs)}");

    public void LogCutViolatesCurrentPoint(Fraction lhs, Fraction rhs) =>
        Log($"  Проверка: текущая точка нарушает отсечение ({F.Num(lhs)} < {F.Num(rhs)}) — отсечение корректно");

    // ---------- Полный метод Гомори (п. 9 ТЗ) ----------

    public void LogGomoryIterationStart(int number, int n, int m, int originalCount)
    {
        LogLine();
        Log($"=== Итерация {number} метода Гомори: всего переменных {n} (из них исходных {originalCount}), ограничений {m} ===");
    }

    public void LogCutAdded(int nAfter) =>
        Log($"  Отсечение добавлено к задаче как новое ограничение с переменной s >= 0 (переменных стало {nAfter})");

    public void LogGomoryIterationsDone(int count) => Log($"=== Итераций метода Гомори выполнено: {count} ===");

    public void LogGomoryIterationLimit(int limit) => Log($"  Достигнут предел итераций метода Гомори ({limit})");

    // ---------- Служебное ----------

    public static string EquationText(int originalCount, Fraction[] coefficients, int slackNumber)
    {
        var sb = new StringBuilder();

        for (int j = 0; j < coefficients.Length - 1; j++)
        {
            if (coefficients[j].IsZero)
                continue;

            string name = j < originalCount ? $"x{j + 1}" : $"s{j - originalCount + 1}";
            AppendTerm(sb, coefficients[j], name);
        }

        if (slackNumber > 0)
            AppendTerm(sb, Fraction.MinusOne, $"s{slackNumber}");

        return sb.Length == 0 ? "0" : sb.ToString();
    }

    private static void AppendTerm(StringBuilder sb, Fraction coefficient, string name)
    {
        if (sb.Length == 0)
        {
            sb.Append(coefficient.Sign < 0 ? $"- {F.Num(-coefficient)}·{name}" : $"{F.Num(coefficient)}·{name}");
            return;
        }

        sb.Append(coefficient.Sign < 0 ? $" - {F.Num(-coefficient)}·{name}" : $" + {F.Num(coefficient)}·{name}");
    }

    public override string ToString() => _sb.ToString();
}

public enum LpStatusName
{
    Optimal,
    Infeasible,
    Unbounded,
    IterationLimitReached
}
