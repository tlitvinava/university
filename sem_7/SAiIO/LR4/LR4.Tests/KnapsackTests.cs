using LR4.Core;
using LR4.Input;
using LR4.Models;

namespace LR4.Tests;

// Модульные тесты задачи о рюкзаке (запуск: dotnet run -- --test).
// Покрытие (п. 6.5 ТЗ): примеры 1–4 из ТЗ, базовый случай k = 1,
// случай v_k > b, случай v_k ≤ b с выбором и без выбора k-го предмета,
// краевые случаи (B = 0, n = 1, нулевые объёмы/ценности), валидация входа,
// сверка с полным перебором.
public static class KnapsackTests
{
    private static int _passed;
    private static int _failed;

    public static bool RunAll()
    {
        _passed = 0;
        _failed = 0;

        Test1_TzExample1_Simple();
        Test2_TzExample2_EdgeBZero();
        Test3_TzExample3_AllItemsFit();
        Test4_TzExample4_ZeroVolumes();
        Test5_BaseCaseK1();
        Test6_ItemHeavierThanCapacity();
        Test7_TakeAndSkipOfKthItem();
        Test8_TiePrefersSkip();
        Test9_EdgeCases();
        Test10_BackwardPassOnExample1();
        Test11_InputValidation();
        Test12_RandomInstancesMatchBruteForce();

        Console.WriteLine($"Пройдено тестов: {_passed}, провалено: {_failed}");
        return _failed == 0;
    }

    // --- Примеры из раздела 4 ТЗ ---

    // Пример 1 (простой): OPT(3, 5) = 7, предметы 1 и 2, объём 5.
    private static void Test1_TzExample1_Simple()
    {
        Start("Тест 1: пример 1 из ТЗ (n = 3, B = 5)");

        ProblemData problem = InputParser.LoadFromJson("""
        {
          "n": 3,
          "B": 5,
          "v": [2, 3, 4],
          "c": [3, 4, 5]
        }
        """);

        Solution solution = KnapsackSolver.Solve(problem);

        Assert(solution.MaxValue == 7, $"ожидалось OPT(3, 5) = 7, получено {solution.MaxValue}");
        AssertSequence(solution.Chosen, [1, 2], "выбранные предметы");
        Assert(solution.TotalVolume == 5, $"ожидалось суммарный объём 5, получено {solution.TotalVolume}");
        Assert(solution.TotalValue == 7, $"ожидалось суммарная ценность 7, получено {solution.TotalValue}");

        // Строка k = 3 таблицы OPT: b = 0..5 → 0, 0, 3, 4, 5, 7.
        AssertVectorRow(solution.Opt, 3, 5, [0, 0, 3, 4, 5, 7], "строка OPT(3, b)");

        Finish();
    }

    // Пример 2 (краевой): n = 1, B = 0, предмет не помещается → OPT = 0.
    private static void Test2_TzExample2_EdgeBZero()
    {
        Start("Тест 2: пример 2 из ТЗ (n = 1, B = 0)");

        ProblemData problem = InputParser.LoadFromJson("""
        {
          "n": 1,
          "B": 0,
          "v": [1],
          "c": [10]
        }
        """);

        Solution solution = KnapsackSolver.Solve(problem);

        Assert(solution.MaxValue == 0, $"ожидалось OPT(1, 0) = 0, получено {solution.MaxValue}");
        Assert(solution.Chosen.Count == 0, "ожидался пустой набор предметов");
        Assert(solution.TotalVolume == 0, "суммарный объём должен быть 0");

        Finish();
    }

    // Пример 3 (все предметы помещаются): OPT(3, 100) = 280, предметы 1, 2, 3.
    private static void Test3_TzExample3_AllItemsFit()
    {
        Start("Тест 3: пример 3 из ТЗ (все предметы помещаются)");

        ProblemData problem = InputParser.LoadFromJson("""
        {
          "n": 3,
          "B": 100,
          "v": [10, 20, 30],
          "c": [60, 100, 120]
        }
        """);

        Solution solution = KnapsackSolver.Solve(problem);

        Assert(solution.MaxValue == 280, $"ожидалось OPT(3, 100) = 280, получено {solution.MaxValue}");
        AssertSequence(solution.Chosen, [1, 2, 3], "выбранные предметы");
        Assert(solution.TotalVolume == 60, $"ожидалось суммарный объём 60, получено {solution.TotalVolume}");

        Finish();
    }

    // Пример 4 (нулевые объёмы): оба предмета берутся, OPT(2, 0) = 8.
    private static void Test4_TzExample4_ZeroVolumes()
    {
        Start("Тест 4: пример 4 из ТЗ (нулевые объёмы)");

        ProblemData problem = InputParser.LoadFromJson("""
        {
          "n": 2,
          "B": 0,
          "v": [0, 0],
          "c": [5, 3]
        }
        """);

        Solution solution = KnapsackSolver.Solve(problem);

        Assert(solution.MaxValue == 8, $"ожидалось OPT(2, 0) = 8, получено {solution.MaxValue}");
        AssertSequence(solution.Chosen, [1, 2], "выбранные предметы");
        Assert(solution.TotalVolume == 0, $"ожидалось суммарный объём 0, получено {solution.TotalVolume}");

        Finish();
    }

    // --- Проверка формул (2)–(3): базовый случай и ветвление по v_k ---

    // Базовый случай k = 1 (п. 2.3 ТЗ): OPT(1, b) = c_1 при v_1 ≤ b, иначе 0.
    private static void Test5_BaseCaseK1()
    {
        Start("Тест 5: базовый случай k = 1 (формула для OPT(1, b))");

        int[] v = [2];
        int[] c = [3];
        int B = 5;

        int[,] opt = KnapsackSolver.FillOpt(v, c, B);

        // Строка k = 0: пустое множество, ценность 0.
        AssertVectorRow(opt, 0, B, [0, 0, 0, 0, 0, 0], "строка OPT(0, b)");

        // Строка k = 1: b < v_1 = 2 → 0, b ≥ 2 → c_1 = 3.
        AssertVectorRow(opt, 1, B, [0, 0, 3, 3, 3, 3], "строка OPT(1, b)");

        // x(1, b): предмет берётся тогда и только тогда, когда помещается.
        bool[,] x = KnapsackSolver.FillX(v, c, B, opt);
        AssertVectorRow(x, 1, B, [false, false, true, true, true, true], "строка x(1, b)");

        Finish();
    }

    // Случай v_k > b (формула (2), вторая ветвь): OPT(k, b) = OPT(k-1, b).
    private static void Test6_ItemHeavierThanCapacity()
    {
        Start("Тест 6: случай v_k > b (предмет k не помещается)");

        int[] v = [5, 3];
        int[] c = [10, 4];
        int B = 4;

        int[,] opt = KnapsackSolver.FillOpt(v, c, B);

        // Предмет 1 (v = 5 > B = 4) никогда не берётся: вся строка нулевая.
        AssertVectorRow(opt, 1, B, [0, 0, 0, 0, 0], "строка OPT(1, b) при v_1 > B");

        // Предмет 2 (v = 3 ≤ b при b ≥ 3): OPT(2, b) = OPT(1, b - 3) + 4 = 4.
        AssertVectorRow(opt, 2, B, [0, 0, 0, 4, 4], "строка OPT(2, b)");

        Solution solution = KnapsackSolver.Solve(new ProblemData(v.Length, B, v, c));
        Assert(solution.MaxValue == 4, $"ожидалось 4, получено {solution.MaxValue}");
        AssertSequence(solution.Chosen, [2], "выбранные предметы");

        Finish();
    }

    // Случай v_k ≤ b (формула (2), первая ветвь): с выбором k-го предмета и без него.
    private static void Test7_TakeAndSkipOfKthItem()
    {
        Start("Тест 7: случай v_k ≤ b — выбор k-го предмета и отказ от него");

        // Взятие 2-го предмета выгоднее: OPT(2, 5) = max(5, OPT(1, 3) + 4) = 9.
        int[] vTake = [3, 2];
        int[] cTake = [5, 4];
        int[,] optTake = KnapsackSolver.FillOpt(vTake, cTake, 5);
        Assert(optTake[2, 5] == 9, $"ожидалось OPT(2, 5) = 9, получено {optTake[2, 5]}");

        bool[,] xTake = KnapsackSolver.FillX(vTake, cTake, 5, optTake);
        Assert(xTake[2, 5], "x(2, 5) должен быть 1: OPT(1, 3) + 4 = 9 > OPT(1, 5) = 5");
        Assert(xTake[1, 3], "x(1, 3) должен быть 1: предмет 1 берётся в остаточной ёмкости 3");

        Solution take = KnapsackSolver.Solve(new ProblemData(vTake.Length, 5, vTake, cTake));
        AssertSequence(take.Chosen, [1, 2], "выбранные предметы (случай выбора k-го предмета)");

        // Отказ от 2-го предмета выгоднее: OPT(2, 3) = max(OPT(1, 3), OPT(1, 1) + 3) = 5.
        int[] vSkip = [3, 2];
        int[] cSkip = [5, 3];
        int[,] optSkip = KnapsackSolver.FillOpt(vSkip, cSkip, 3);
        Assert(optSkip[2, 3] == 5, $"ожидалось OPT(2, 3) = 5, получено {optSkip[2, 3]}");

        bool[,] xSkip = KnapsackSolver.FillX(vSkip, cSkip, 3, optSkip);
        Assert(!xSkip[2, 3], "x(2, 3) должен быть 0: OPT(1, 1) + 3 = 3 < OPT(1, 3) = 5");

        Solution skip = KnapsackSolver.Solve(new ProblemData(vSkip.Length, 3, vSkip, cSkip));
        AssertSequence(skip.Chosen, [1], "выбранные предметы (случай отказа от k-го предмета)");

        Finish();
    }

    // Равенство вариантов: по формуле (3) строгое «>», поэтому при равенстве x(k, b) = 0.
    private static void Test8_TiePrefersSkip()
    {
        Start("Тест 8: равенство OPT(k-1, b - v_k) + c_k = OPT(k-1, b) → x(k, b) = 0");

        int[] v = [3, 1];
        int[] c = [5, 5];
        int B = 3;

        int[,] opt = KnapsackSolver.FillOpt(v, c, B);

        // Взятие 2-го предмета даёт столько же, сколько и отказ:
        // OPT(1, 2) + 5 = 0 + 5 = 5 = OPT(1, 3) — при равенстве предмет не берётся.
        Assert(opt[2, 3] == 5, $"ожидалось OPT(2, 3) = 5, получено {opt[2, 3]}");

        bool[,] x = KnapsackSolver.FillX(v, c, B, opt);
        Assert(!x[2, 3], "x(2, 3) должен быть 0: 5 > 5 ложно (строгое неравенство в формуле (3))");

        Solution solution = KnapsackSolver.Solve(new ProblemData(v.Length, B, v, c));
        Assert(solution.MaxValue == 5, $"ожидалось 5, получено {solution.MaxValue}");
        AssertSequence(solution.Chosen, [1], "выбранные предметы");

        Finish();
    }

    // Краевые случаи (п. 6.5 ТЗ): B = 0, n = 1, нулевые ценности.
    private static void Test9_EdgeCases()
    {
        Start("Тест 9: краевые случаи (B = 0, n = 1, нулевые ценности)");

        // B = 0 при положительных объёмах: взять нечего.
        var zeroCapacity = KnapsackSolver.Solve(new ProblemData(2, 0, [2, 3], [7, 8]));
        Assert(zeroCapacity.MaxValue == 0, $"ожидалось 0 при B = 0, получено {zeroCapacity.MaxValue}");
        Assert(zeroCapacity.Chosen.Count == 0, "при B = 0 набор предметов должен быть пуст");

        // Нулевые ценности: взять предметы можно (v ≤ B), но выгоды нет — строгого «>» нет.
        var zeroValues = KnapsackSolver.Solve(new ProblemData(2, 5, [2, 3], [0, 0]));
        Assert(zeroValues.MaxValue == 0, $"ожидалось 0 при нулевых ценностях, получено {zeroValues.MaxValue}");
        Assert(zeroValues.Chosen.Count == 0, "при нулевых ценностях предметы не выбираются");

        // n = 1, предмет помещается.
        var singleFit = KnapsackSolver.Solve(new ProblemData(1, 5, [5], [7]));
        Assert(singleFit.MaxValue == 7, $"ожидалось 7, получено {singleFit.MaxValue}");
        AssertSequence(singleFit.Chosen, [1], "выбранные предметы");

        // n = 1, предмет не помещается (B > 0, но v_1 > B).
        var singleTooHeavy = KnapsackSolver.Solve(new ProblemData(1, 4, [5], [7]));
        Assert(singleTooHeavy.MaxValue == 0, $"ожидалось 0, получено {singleTooHeavy.MaxValue}");
        Assert(singleTooHeavy.Chosen.Count == 0, "набор предметов должен быть пуст");

        // Нулевые объёмы и нулевые ценности одновременно.
        var allZero = KnapsackSolver.Solve(new ProblemData(2, 0, [0, 0], [0, 0]));
        Assert(allZero.MaxValue == 0, $"ожидалось 0, получено {allZero.MaxValue}");
        Assert(allZero.Chosen.Count == 0, "набор предметов должен быть пуст");

        Finish();
    }

    // Обратный ход (п. 2.4 ТЗ, формула (4)): проход по x(i, remaining) с остаточной ёмкостью.
    private static void Test10_BackwardPassOnExample1()
    {
        Start("Тест 10: обратный ход по таблице x (формула (4))");

        int[] v = [2, 3, 4];
        int[] c = [3, 4, 5];
        int B = 5;

        int[,] opt = KnapsackSolver.FillOpt(v, c, B);
        bool[,] x = KnapsackSolver.FillX(v, c, B, opt);

        // Шаг 1: x(3, B) — предмет 3 (v = 4 ≤ 5), но OPT(2, 1) + 5 = 5 < OPT(2, 5) = 7.
        Assert(!x[3, 5], "x(3, 5) должен быть 0");

        // Шаг 2: remaining = 5, x(2, 5): OPT(1, 2) + 4 = 7 > OPT(1, 5) = 3 → берём предмет 2.
        Assert(x[2, 5], "x(2, 5) должен быть 1");

        // Шаг 3: remaining = 5 - 3 = 2, x(1, 2): OPT(0, 0) + 3 = 3 > OPT(0, 2) = 0 → берём предмет 1.
        Assert(x[1, 2], "x(1, 2) должен быть 1");

        List<int> chosen = KnapsackSolver.Restore(v, B, x);
        AssertSequence(chosen, [1, 2], "набор, восстановленный обратным ходом");

        Finish();
    }

    // Валидация входных данных (п. 3.1.4 ТЗ).
    private static void Test11_InputValidation()
    {
        Start("Тест 11: валидация входных данных");

        AssertThrows<InputDataException>(
            () => InputParser.LoadFromJson(""), "пустые входные данные");
        AssertThrows<InputDataException>(
            () => InputParser.LoadFromJson("{ n: 3 }"), "некорректный JSON");
        AssertThrows<InputDataException>(
            () => InputParser.LoadFromJson("""{ "B": 5, "v": [1], "c": [1] }"""),
            "отсутствует поле n");
        AssertThrows<InputDataException>(
            () => InputParser.LoadFromJson("""{ "n": 1, "v": [1], "c": [1] }"""),
            "отсутствует поле B");
        AssertThrows<InputDataException>(
            () => InputParser.LoadFromJson("""{ "n": 1, "B": 5, "c": [1] }"""),
            "отсутствует массив v");
        AssertThrows<InputDataException>(
            () => InputParser.LoadFromJson("""{ "n": 1, "B": 5, "v": [1] }"""),
            "отсутствует массив c");
        AssertThrows<InputDataException>(
            () => InputParser.LoadFromJson("""{ "n": 0, "B": 5, "v": [], "c": [] }"""),
            "n = 0 (n должно быть ≥ 1)");
        AssertThrows<InputDataException>(
            () => InputParser.LoadFromJson("""{ "n": 1, "B": -1, "v": [1], "c": [1] }"""),
            "отрицательная вместимость B");
        AssertThrows<InputDataException>(
            () => InputParser.LoadFromJson("""{ "n": 2, "B": 5, "v": [1, -2], "c": [1, 1] }"""),
            "отрицательный объём предмета");
        AssertThrows<InputDataException>(
            () => InputParser.LoadFromJson("""{ "n": 2, "B": 5, "v": [1, 2], "c": [1, -1] }"""),
            "отрицательная ценность предмета");
        AssertThrows<InputDataException>(
            () => InputParser.LoadFromJson("""{ "n": 3, "B": 5, "v": [1, 2], "c": [1, 2, 3] }"""),
            "длина массива v не равна n");
        AssertThrows<InputDataException>(
            () => InputParser.LoadFromFile("nonexistent_file.json"),
            "несуществующий файл");

        // Проверки в доменной модели (guard-клаузы ProblemData).
        AssertThrows<ArgumentException>(() => new ProblemData(0, 0, [], []), "ProblemData: n = 0");
        AssertThrows<ArgumentException>(() => new ProblemData(-1, 0, [], []), "ProblemData: n < 0");
        AssertThrows<ArgumentException>(
            () => new ProblemData(1, -1, [1], [1]), "ProblemData: B < 0");
        AssertThrows<ArgumentException>(
            () => new ProblemData(1, 1, [1], []), "ProblemData: длина c ≠ n");

        Finish();
    }

    // Сверка с полным перебором на случайных задачах + проверка инвариантов.
    private static void Test12_RandomInstancesMatchBruteForce()
    {
        Start("Тест 12: случайные задачи против полного перебора (50 итераций)");

        var random = new Random(42); // фиксированный seed — тест детерминирован

        for (int iteration = 0; iteration < 50; iteration++)
        {
            int n = random.Next(1, 7);   // n = 1..6
            int B = random.Next(0, 10);  // B = 0..9
            var v = new int[n];
            var c = new int[n];
            for (int i = 0; i < n; i++)
            {
                v[i] = random.Next(0, 8); // объёмы 0..7 (включая 0)
                c[i] = random.Next(0, 11); // ценности 0..10 (включая 0)
            }

            var problem = new ProblemData(n, B, v, c);
            Solution solution = KnapsackSolver.Solve(problem);
            int expected = BruteForceMaxValue(v, c, B);

            if (solution.MaxValue != expected)
            {
                _failed++;
                Console.WriteLine(
                    $"ПРОВАЛ: n = {n}, B = {B}, v = [{string.Join(", ", v)}], c = [{string.Join(", ", c)}]: " +
                    $"ожидалось {expected} (перебор), получено {solution.MaxValue}");
                continue;
            }

            _passed++;

            // Инварианты решения: объём ≤ B, предметы уникальны, ценность = OPT(n, B).
            Assert(solution.TotalVolume <= B,
                $"объём {solution.TotalVolume} превышает B = {B} (n = {n}, B = {B})");
            Assert(solution.Chosen.Distinct().Count() == solution.Chosen.Count,
                $"предметы повторяются (n = {n}, B = {B})");
            Assert(solution.TotalValue == solution.MaxValue,
                $"ценность набора {solution.TotalValue} ≠ OPT(n, B) = {solution.MaxValue} (n = {n}, B = {B})");
            Assert(solution.Chosen.All(i => i >= 1 && i <= n),
                $"номера предметов вне диапазона 1..{n}");
        }

        Finish();
    }

    // Полный перебор всех подмножеств предметов (2^n) — эталон для сравнения.
    private static int BruteForceMaxValue(int[] v, int[] c, int B)
    {
        int n = v.Length;
        int best = 0;

        for (int mask = 0; mask < 1 << n; mask++)
        {
            int volume = 0;
            int value = 0;
            for (int i = 0; i < n; i++)
            {
                if ((mask >> i & 1) == 0)
                    continue;
                volume += v[i];
                value += c[i];
            }

            if (volume <= B && value > best)
                best = value;
        }

        return best;
    }

    // --- Вспомогательные методы тестового харнесса ---

    private static void Start(string name) => Console.WriteLine(name);

    private static void Finish() => Console.WriteLine("  OK");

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

    private static void AssertSequence(IReadOnlyList<int> actual, int[] expected, string name)
    {
        if (actual.Count == expected.Length && actual.SequenceEqual(expected))
        {
            _passed++;
            return;
        }

        _failed++;
        Console.WriteLine(
            $"ПРОВАЛ: {name} = [{string.Join(", ", actual)}] вместо [{string.Join(", ", expected)}]");
    }

    // Строка k таблицы OPT(k, b) для b = 0..B.
    private static void AssertVectorRow(int[,] opt, int k, int B, int[] expected, string name)
    {
        var actual = new int[B + 1];
        for (int b = 0; b <= B; b++)
            actual[b] = opt[k, b];

        if (actual.SequenceEqual(expected))
        {
            _passed++;
            return;
        }

        _failed++;
        Console.WriteLine(
            $"ПРОВАЛ: {name} = [{string.Join(", ", actual)}] вместо [{string.Join(", ", expected)}]");
    }

    // Строка k таблицы признаков x(k, b) для b = 0..B.
    private static void AssertVectorRow(bool[,] x, int k, int B, bool[] expected, string name)
    {
        var actual = new bool[B + 1];
        for (int b = 0; b <= B; b++)
            actual[b] = x[k, b];

        if (actual.SequenceEqual(expected))
        {
            _passed++;
            return;
        }

        _failed++;
        string actualStr = string.Join(", ", actual.Select(bit => bit ? "1" : "0"));
        string expectedStr = string.Join(", ", expected.Select(bit => bit ? "1" : "0"));
        Console.WriteLine($"ПРОВАЛ: {name} = [{actualStr}] вместо [{expectedStr}]");
    }

    private static void AssertThrows<T>(Action action, string message) where T : Exception
    {
        try
        {
            action();
        }
        catch (T)
        {
            _passed++;
            return;
        }
        catch (Exception ex)
        {
            _failed++;
            Console.WriteLine($"ПРОВАЛ: {message}: ожидалось исключение {typeof(T).Name}, получено {ex.GetType().Name}");
            return;
        }

        _failed++;
        Console.WriteLine($"ПРОВАЛ: {message}: ожидалось исключение {typeof(T).Name}, но исключение не выброшено");
    }
}
