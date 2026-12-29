using System.Numerics;
using LR2.Core;
using LR2.Input;
using LR2.Models;
using LR2.Utils;

namespace LR2.Tests;

public static class GomoryTests
{
    private static int _passed;
    private static int _failed;

    public static bool RunAll()
    {
        _passed = 0;
        _failed = 0;

        Test1_TzExampleWithReadySolution();
        Test2_TzExampleThroughSimplex();
        Test3_IntegerOptimalPlan();
        Test4_InfeasibleRelaxation();
        Test5_InfeasibleIntegerProblemDetectedByCut();
        Test6_UnboundedRelaxation();
        Test7_FullMethodOnTzExample();
        Test8_InputValidation();
        Test9_Utils();
        Test10_ShiftedRightHandSide();
        Test11_ReadySolutionWithGivenBasis();

        Console.WriteLine($"Пройдено тестов: {_passed}, провалено: {_failed}");
        return _failed == 0;
    }

    private static void Test1_TzExampleWithReadySolution()
    {
        Start("Тест 1: отсечение Гомори для примера из ТЗ (готовое решение ЛП)");

        const string json = """
        {
          "n": 4,
          "m": 2,
          "c": [2, 2, 0, 0],
          "A": [[3, 2, 1, 0], [-3, 2, 0, 1]],
          "b": [6, 0],
          "lpSolution": { "x": [1, "3/2", 0, 0], "B": [1, 2] }
        }
        """;

        ProblemData problem = InputParser.Parse(json);
        var logger = new Logger();
        SolveResult result = new GomorySolver(logger).SolveOnce(problem);

        Assert(result.Outcome == SolveOutcome.CutGenerated, "ожидалось построение отсечения");

        GomoryCut cut = result.Cut!;
        Assert(cut.VariableIndex == 1, $"дробная компонента должна быть x2, получено x{cut.VariableIndex + 1}");
        Assert(cut.PositionInBasis == 2, $"ожидалось k = 2, получено k = {cut.PositionInBasis}");
        Assert(cut.VariableValue == new Fraction(new BigInteger(3), new BigInteger(2)), "x2 должно быть равно 3/2");
        Assert(cut.RightHandSide == new Fraction(new BigInteger(1), new BigInteger(2)), "свободный член должен быть 1/2");

        Fraction quarter = new Fraction(BigInteger.One, new BigInteger(4));
        Fraction[] expected = [0, 0, quarter, quarter, -1];
        AssertVector(cut.Coefficients, expected, "вектор коэффициентов отсечения");

        AssertMatrix(cut.BasisInverse, [[new Fraction(1, 6), new Fraction(-1, 6)], [quarter, quarter]], "A_B^(−1)");
        AssertMatrix(cut.Transformed, [[new Fraction(1, 6), new Fraction(-1, 6)], [quarter, quarter]], "A_B^(−1) A_N");
        AssertVector(cut.Row, [quarter, quarter], "строка l");
        AssertVector(cut.RowFractionalParts, [quarter, quarter], "дробные части {l_j}");
        AssertVector(cut.Basis, [0, 1], "базисные индексы (0-based)");
        AssertVector(cut.NonBasic, [2, 3], "небазисные индексы (0-based)");

        Finish(logger);
    }

    private static void Test2_TzExampleThroughSimplex()
    {
        Start("Тест 2: пример из ТЗ, решаемый симплекс-методом");

        ProblemData problem = InputParser.Parse("""
        {
          "n": 4,
          "m": 2,
          "c": [2, 2, 0, 0],
          "A": [[3, 2, 1, 0], [-3, 2, 0, 1]],
          "b": [6, 0]
        }
        """);

        var logger = new Logger();
        SolveResult result = new GomorySolver(logger).SolveOnce(problem);

        Assert(result.Outcome == SolveOutcome.CutGenerated, "ожидалось построение отсечения");

        LpSolution lp = result.LpSolution!;
        Assert(lp.Status == LpStatus.Optimal, "симплекс-метод должен найти оптимум");
        Assert(result.LpSolution!.ObjectiveValue == 5, $"ожидалось z = 5, получено {F.Num(lp.ObjectiveValue)}");
        AssertVector(lp.X, [1, new Fraction(3, 2), 0, 0], "оптимальный план ЛП");
        AssertVector(lp.Basis, [0, 1], "базисные индексы симплекс-метода");

        Fraction quarter = new Fraction(1, 4);
        AssertVector(result.Cut!.Coefficients, [0, 0, quarter, quarter, -1], "вектор коэффициентов отсечения");
        Assert(result.Cut.PositionInBasis == 2, "ожидалось k = 2");

        Finish(logger);
    }

    private static void Test3_IntegerOptimalPlan()
    {
        Start("Тест 3: задача с целочисленным оптимальным планом");

        ProblemData problem = InputParser.Parse("""
        {
          "n": 2,
          "m": 1,
          "c": [1, 2],
          "A": [[2, 1]],
          "b": [6]
        }
        """);

        SolveResult result = new GomorySolver(new Logger()).SolveOnce(problem);

        Assert(result.Outcome == SolveOutcome.IntegerOptimal, "ожидался целочисленный оптимальный план");
        AssertVector(result.Solution!, [0, 6], "оптимальный план");
        Assert(result.ObjectiveValue == 12, $"ожидалось c^T x = 12, получено {F.Num(result.ObjectiveValue)}");

        // Полный метод должен сразу остановиться, не построив ни одного отсечения
        SolveResult full = new GomorySolver(new Logger()).SolveFull(problem);
        Assert(full.Outcome == SolveOutcome.IntegerOptimal && full.Cuts.Count == 0,
            "полный метод должен завершиться без отсечений");

        Finish(null);
    }

    private static void Test4_InfeasibleRelaxation()
    {
        Start("Тест 4: несовместная задача");

        ProblemData problem = InputParser.Parse("""
        {
          "n": 2,
          "m": 1,
          "c": [1, 1],
          "A": [[1, 1]],
          "b": [-1]
        }
        """);

        var logger = new Logger();
        SolveResult result = new GomorySolver(logger).SolveOnce(problem);

        Assert(result.Outcome == SolveOutcome.InfeasibleOrUnbounded, "ожидалось сообщение о несовместности");
        Assert(result.LpSolution!.Status == LpStatus.Infeasible,
            $"симплекс-метод должен вернуть статус Infeasible, получено {result.LpSolution.Status}");

        Finish(logger);
    }

    private static void Test5_InfeasibleIntegerProblemDetectedByCut()
    {
        Start("Тест 5: несовместность целочисленной задачи, обнаруженная отсечением");

        ProblemData problem = InputParser.Parse("""
        {
          "n": 2,
          "m": 1,
          "c": [1, 1],
          "A": [[2, 2]],
          "b": [3]
        }
        """);

        var logger = new Logger();
        var solver = new GomorySolver(logger);

        SolveResult single = solver.SolveOnce(problem);
        Assert(single.Outcome == SolveOutcome.CutGenerated, "первый прогон должен построить отсечение");
        // {l_j} = [0], поэтому отсечение принимает вид 0 − s = 1/2, целых планов нет
        AssertVector(single.Cut!.Coefficients, [0, 0, -1], "отсечение - s = 1/2");
        Assert(single.Cut.RightHandSide == new Fraction(1, 2), "свободный член отсечения должен быть 1/2");

        SolveResult full = solver.SolveFull(problem);
        Assert(full.Outcome == SolveOutcome.InfeasibleOrUnbounded,
            "полный метод должен обнаружить несовместность");
        Assert(full.Cuts.Count >= 1, "должно быть построено хотя бы одно отсечение");

        Finish(logger);
    }

    private static void Test6_UnboundedRelaxation()
    {
        Start("Тест 6: неограниченная задача");

        ProblemData problem = InputParser.Parse("""
        {
          "n": 2,
          "m": 1,
          "c": [1, 0],
          "A": [[1, -1]],
          "b": [1]
        }
        """);

        var logger = new Logger();
        SolveResult result = new GomorySolver(logger).SolveOnce(problem);

        Assert(result.Outcome == SolveOutcome.InfeasibleOrUnbounded, "ожидалось сообщение о неограниченности");
        Assert(result.LpSolution!.Status == LpStatus.Unbounded,
            $"симплекс-метод должен вернуть статус Unbounded, получено {result.LpSolution.Status}");

        Finish(logger);
    }

    private static void Test7_FullMethodOnTzExample()
    {
        Start("Тест 7: полный метод Гомори (п. 9 ТЗ) на примере из ТЗ");

        ProblemData problem = InputParser.Parse("""
        {
          "n": 4,
          "m": 2,
          "c": [2, 2, 0, 0],
          "A": [[3, 2, 1, 0], [-3, 2, 0, 1]],
          "b": [6, 0]
        }
        """);

        var logger = new Logger();
        SolveResult result = new GomorySolver(logger).SolveFull(problem);

        Assert(result.Outcome == SolveOutcome.IntegerOptimal, $"ожидался целочисленный оптимум, получено {result.Outcome}");
        Assert(result.Cuts.Count >= 1, "метод должен был построить отсечения");
        Assert(result.ObjectiveValue == 4, $"ожидалось z = 4, получено {F.Num(result.ObjectiveValue)}");

        Fraction[] x = result.Solution!;
        Assert(x.Length == problem.N, "план должен содержать только исходные переменные");
        Assert(x.All(v => v.IsInteger && v.Sign >= 0), "план должен быть целочисленным и неотрицательным");
        Assert(result.ObjectiveValue == Matrix.Dot(Matrix.FromInts(problem.C), x), "значение c^T x неверно");
        AssertVector(Matrix.Multiply(Matrix.FromInts(problem.A), x), Matrix.FromInts(problem.B),
            "условие A x = b не выполнено");

        Finish(logger);
    }

    private static void Test10_ShiftedRightHandSide()
    {
        Start("Тест 10: пример с c = (1, 1, 0, 0) и b = (3, 3)");

        const string json = """
        {
          "n": 4,
          "m": 2,
          "c": [1, 1, 0, 0],
          "A": [[3, 2, 1, 0], [-3, 2, 0, 1]],
          "b": [3, 3]
        }
        """;

        ProblemData problem = InputParser.Parse(json);
        var logger = new Logger();
        SolveResult once = new GomorySolver(logger).SolveOnce(problem);

        Assert(once.Outcome == SolveOutcome.CutGenerated, "ожидалось построение отсечения");

        LpSolution lp = once.LpSolution!;
        Assert(lp.ObjectiveValue == new Fraction(3, 2), $"ожидалось z = 3/2, получено {F.Num(lp.ObjectiveValue)}");
        AssertVector(lp.X, [0, new Fraction(3, 2), 0, 0], "оптимальный план ЛП");
        AssertVector(Matrix.Multiply(Matrix.FromInts(problem.A), lp.X), Matrix.FromInts(problem.B),
            "оптимальный план ЛП должен удовлетворять A x = b");

        // План из ТЗ (1, 3/2, 0, 0) соответствует b = (6, 0), а не b = (3, 3)
        Fraction[] tzPlan = [1, new Fraction(3, 2), 0, 0];
        Fraction[] tzImage = Matrix.Multiply(Matrix.FromInts(problem.A), tzPlan);
        Assert(tzImage[0] != problem.B[0] || tzImage[1] != problem.B[1],
            "план (1, 3/2, 0, 0) не должен быть допустимым при b = (3, 3)");

        Fraction half = new Fraction(1, 2);
        AssertVector(once.Cut!.Coefficients, [half, 0, half, 0, -1], "вектор коэффициентов отсечения");
        Assert(once.Cut.RightHandSide == half, $"ожидалось 1/2, получено {F.Num(once.Cut.RightHandSide)}");
        Assert(once.Cut.VariableIndex == 1, "ожидался индекс 1 дробной компоненты");
        Assert(once.Cut.PositionInBasis == 1, "ожидалось k = 1: x2 первый в базисе (2, 4)");

        SolveResult full = new GomorySolver(new Logger()).SolveFull(InputParser.Parse(json));
        Assert(full.Outcome == SolveOutcome.IntegerOptimal, $"ожидался целочисленный оптимум, получено {full.Outcome}");
        Assert(full.ObjectiveValue == 1, $"ожидалось z = 1, получено {F.Num(full.ObjectiveValue)}");
        AssertVector(Matrix.Multiply(Matrix.FromInts(problem.A), full.Solution!), Matrix.FromInts(problem.B),
            "условие A x = b не выполнено");

        Finish(logger);
    }

    private static void Test11_ReadySolutionWithGivenBasis()
    {
        Start("Тест 11: готовое решение ЛП с базисом (1, 2) => отсечение 1/4 x3 + 1/4 x4 − s = 1/2");

        ProblemData problem = InputParser.Parse("""
        {
          "n": 4,
          "m": 2,
          "c": [1, 1, 0, 0],
          "A": [[3, 2, 1, 0], [-3, 2, 0, 1]],
          "b": [3, 3],
          "lpSolution": { "x": [0, "3/2", 0, 0], "B": [1, 2] }
        }
        """);

        var logger = new Logger();
        SolveResult result = new GomorySolver(logger).SolveOnce(problem);

        Assert(result.Outcome == SolveOutcome.CutGenerated, "ожидалось построение отсечения");
        Assert(result.LpSolution!.ObjectiveValue == new Fraction(3, 2), "ожидалось z = 3/2");

        GomoryCut cut = result.Cut!;
        Assert(cut.VariableIndex == 1, "ожидался индекс 1 дробной компоненты (x2 = 3/2)");
        Assert(cut.PositionInBasis == 2, "ожидалось k = 2: x2 второй в базисе (1, 2)");
        AssertVector(cut.Basis, [0, 1], "базисные индексы");
        AssertVector(cut.NonBasic, [2, 3], "небазисные индексы");

        Fraction quarter = new Fraction(1, 4);
        Fraction sixth = new Fraction(1, 6);
        AssertMatrix(cut.BasisInverse, [[sixth, -sixth], [quarter, quarter]], "A_B^(−1)");
        AssertMatrix(cut.Transformed, [[sixth, -sixth], [quarter, quarter]], "A_B^(−1) A_N");
        AssertVector(cut.Row, [quarter, quarter], "строка l");
        AssertVector(cut.RowFractionalParts, [quarter, quarter], "дробные части строки l");
        AssertVector(cut.Coefficients, [0, 0, quarter, quarter, -1], "вектор коэффициентов отсечения");
        Assert(cut.RightHandSide == new Fraction(1, 2), "ожидался свободный член 1/2");

        // Отсечение должно нарушаться в текущей точке x̄: 1/4·x3 + 1/4·x4 = 0 < 1/2
        Assert(cut.SlackNumber(4) == 1, "новая переменная должна называться s1");
        Fraction sumAtCurrent = cut.Row[0] * problem.ReadySolution![2] + cut.Row[1] * problem.ReadySolution[3];
        Assert(sumAtCurrent < cut.RightHandSide,
            $"отсечение должно отсекать точку x̄: {F.Num(sumAtCurrent)} < {F.Num(cut.RightHandSide)}");

        Finish(logger);
    }

    private static void Test8_InputValidation()
    {
        Start("Тест 8: валидация входных данных и обработка ошибок");

        AssertThrows(() => InputParser.Parse("""
        { "n": 2, "m": 1, "c": [1], "A": [[1, 1]], "b": [1] }
        """), "неверная длина c должна отклоняться");

        AssertThrows(() => InputParser.Parse("""
        { "n": 2, "m": 2, "c": [1, 1], "A": [[1, 1]], "b": [1, 2] }
        """), "неверное число строк матрицы A должно отклоняться");

        AssertThrows(() => InputParser.Parse("""
        { "n": 1, "m": 1, "c": [1], "A": [[1]], "b": [1], "mode": "unknown" }
        """), "неизвестный режим должен отклоняться");

        AssertThrows(() => InputParser.Parse("""
        { "n": 2, "m": 1, "c": [1, 1], "A": [[1, 1]], "b": [1], "lpSolution": { "x": [1], "B": [1] } }
        """), "неверная длина готового плана должна отклоняться");

        AssertThrows(() => InputParser.Parse("""
        { "n": 2, "m": 1, "c": [1, 1], "A": [[1, 1]], "b": [1], "lpSolution": { "x": [1, 1], "B": [5] } }
        """), "индекс базиса вне диапазона должен отклоняться");

        // Готовый план без дробных компонент: отсечение строить нечего
        ProblemData integerReady = InputParser.Parse("""
        {
          "n": 2, "m": 1, "c": [1, 2], "A": [[2, 1]], "b": [6],
          "lpSolution": { "x": [0, 6], "B": [2] }
        }
        """);
        SolveResult ok = new GomorySolver(new Logger()).SolveOnce(integerReady);
        Assert(ok.Outcome == SolveOutcome.IntegerOptimal, "целочисленный готовый план должен возвращаться как оптимум");

        // Готовый план, не соответствующий указанному базису: A_B^(−1) b ≠ x_i
        ProblemData wrongReady = InputParser.Parse("""
        {
          "n": 2, "m": 2, "c": [1, 1], "A": [[1, 0], [0, 1]], "b": [2, 3],
          "lpSolution": { "x": ["1/2", "3/2"], "B": [1, 2] }
        }
        """);
        AssertThrows(() => new GomorySolver(new Logger()).SolveOnce(wrongReady),
            "план, противоречащий базису, должен отклоняться");

        // Вырожденная базисная матрица
        ProblemData singular = InputParser.Parse("""
        {
          "n": 3, "m": 2, "c": [1, 1, 1], "A": [[1, 1, 1], [2, 2, 2]], "b": [2, 4],
          "lpSolution": { "x": ["3/2", "1/2", 0], "B": [1, 2] }
        }
        """);
        AssertThrows(() => new GomorySolver(new Logger()).SolveOnce(singular),
            "вырожденная A_B должна отклоняться");

        Finish(null);
    }

    private static void Test9_Utils()
    {
        Start("Тест 9: точная арифметика и матричные операции");

        Fraction half = new Fraction(1, 2);
        Fraction quarter = new Fraction(1, 4);
        Assert(half + quarter == new Fraction(3, 4), "1/2 + 1/4 должно быть 3/4");
        Assert(new Fraction(-1, 2).FracPart == half, "дробная часть −1/2 должна быть 1/2");
        Assert(new Fraction(-1, 2).Floor == -1, "floor(−1/2) должен быть −1");
        Assert(new Fraction(3, 2).Floor == 1 && new Fraction(3, 2).Ceil == 2, "floor/ceil для 3/2");
        Assert(Fraction.Parse("1.5") == new Fraction(3, 2), "разбор строки 1.5");
        Assert(Fraction.Parse("-3/4") == new Fraction(-3, 4), "разбор строки −3/4");
        Assert(Fraction.Parse("2.5e-1") == quarter, "разбор строки 2.5e-1");
        Assert(new Fraction(4, 6) == new Fraction(2, 3), "дробь должна сокращаться");

        var a = Matrix.FromInts(new[,] { { 3, 2 }, { -3, 2 } });
        AssertMatrix(Matrix.Inverse(a), [[new Fraction(1, 6), new Fraction(-1, 6)], [quarter, quarter]],
            "обращение матрицы A_B из ТЗ");

        var singular = Matrix.FromInts(new[,] { { 1, 1 }, { 2, 2 } });
        AssertThrows(() => Matrix.Inverse(singular), "обращение вырожденной матрицы должно отклоняться");

        Finish(null);
    }

    // ---------- вспомогательные методы ----------

    private static void Start(string title)
    {
        Console.WriteLine($"=== {title} ===");
    }

    private static void Finish(Logger? logger)
    {
        if (logger is not null)
            Console.Write(logger);
        Console.WriteLine($"OK\n");
    }

    private static void Assert(bool condition, string message)
    {
        if (condition)
        {
            _passed++;
            return;
        }

        _failed++;
        Console.WriteLine($"ПРОВАЛ: {message}");
    }

    private static void AssertVector(Fraction[] actual, Fraction[] expected, string name)
    {
        if (actual.Length != expected.Length)
        {
            _failed++;
            Console.WriteLine($"ПРОВАЛ: {name}: длина {actual.Length} вместо {expected.Length}");
            return;
        }

        for (int i = 0; i < expected.Length; i++)
        {
            if (actual[i] == expected[i])
            {
                _passed++;
                continue;
            }

            _failed++;
            Console.WriteLine($"ПРОВАЛ: {name}[{i + 1}] = {F.Num(actual[i])} вместо {F.Num(expected[i])}");
        }
    }

    private static void AssertVector(int[] actual, int[] expected, string name)
    {
        if (!actual.SequenceEqual(expected))
        {
            _failed++;
            Console.WriteLine($"ПРОВАЛ: {name} = {F.Vec(actual)} вместо {F.Vec(expected)}");
            return;
        }

        _passed++;
    }

    private static void AssertIntegerVector(Fraction[] actual, int[] expected, string name)
    {
        if (actual.Length != expected.Length || !actual.Select(v => (int)v.ToBigInteger()).SequenceEqual(expected))
        {
            _failed++;
            Console.WriteLine($"ПРОВАЛ: {name} = {F.Vec(actual)} вместо {F.Vec(expected)}");
            return;
        }

        _passed++;
    }

    private static void AssertMatrix(Fraction[,] actual, Fraction[][] expected, string name)
    {
        if (actual.GetLength(0) != expected.Length || actual.GetLength(1) != expected[0].Length)
        {
            _failed++;
            Console.WriteLine($"ПРОВАЛ: {name}: размер {actual.GetLength(0)}x{actual.GetLength(1)} вместо {expected.Length}x{expected[0].Length}");
            return;
        }

        for (int i = 0; i < expected.Length; i++)
        {
            for (int j = 0; j < expected[i].Length; j++)
            {
                if (actual[i, j] == expected[i][j])
                {
                    _passed++;
                    continue;
                }

                _failed++;
                Console.WriteLine($"ПРОВАЛ: {name}[{i + 1},{j + 1}] = {F.Num(actual[i, j])} вместо {F.Num(expected[i][j])}");
            }
        }
    }

    private static void AssertThrows(Action action, string message)
    {
        try
        {
            action();
        }
        catch (Exception)
        {
            _passed++;
            return;
        }

        _failed++;
        Console.WriteLine($"ПРОВАЛ: {message}");
    }
}
