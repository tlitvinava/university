using LR4.Core;
using LR4.Input;
using LR4.Models;
using LR4.Tests;

// Точка входа: dotnet run --project LR4 -- [файл.json] [--verbose]
//              dotnet run --project LR4 -- --demo | --test | --help
return Run(args);

// Шаг 1: разбор аргументов.
static int Run(string[] args)
{
    bool verbose = false;
    bool demo = false;
    bool test = false;
    string? filePath = null;

    foreach (string arg in args)
    {
        switch (arg)
        {
            case "--test":
                test = true;
                break;
            case "--verbose" or "-v":
                verbose = true;
                break;
            case "--demo":
                demo = true;
                break;
            case "--help" or "-h":
                PrintUsage();
                return 0;
            default:
                if (arg.StartsWith('-'))
                {
                    Console.Error.WriteLine($"Неизвестный параметр: {arg}");
                    PrintUsage();
                    return 1;
                }

                if (filePath is not null)
                {
                    Console.Error.WriteLine("Указано более одного файла с данными.");
                    PrintUsage();
                    return 1;
                }

                filePath = arg;
                break;
        }
    }

    // Модульные тесты (п. 6.5 ТЗ): dotnet run -- --test
    if (test)
        return KnapsackTests.RunAll() ? 0 : 1;

    // ------ Шаг 2: ввод и валидация данных ------
    // Источник: JSON-файл, stdin или встроенный пример из ТЗ (--demo).
    ProblemData problem;
    try
    {
        if (demo)
        {
            problem = InputParser.CreateDemo();
        }
        else if (filePath is not null)
        {
            problem = InputParser.LoadFromFile(filePath);
        }
        else
        {
            if (!Console.IsInputRedirected)
                Console.Error.WriteLine("Введите данные задачи в формате JSON (для завершения ввода — Ctrl+Z, Enter):");
            problem = InputParser.LoadFromJson(Console.In.ReadToEnd());
        }
    }
    catch (InputDataException ex)
    {
        Console.Error.WriteLine($"Ошибка входных данных: {ex.Message}");
        return 2;
    }

    Console.WriteLine("Входные данные:");
    Console.WriteLine($"  n = {problem.N}, B = {problem.B}");
    Console.WriteLine($"  v = [{string.Join(", ", problem.V)}]");
    Console.WriteLine($"  c = [{string.Join(", ", problem.C)}]");
    Console.WriteLine();

    // ------ Шаг 3: решение задачи ДП (п. 3.1.2 ТЗ) ------
    // Внутри Solve: Шаг 3.1 прямой ход (FillOpt, FillX) → Шаг 3.2 обратный ход (Restore)
    // → Шаг 3.3 проверка инвариантов (Σ v ≤ B, уникальность, Σ c = OPT(n, B)).
    Solution solution;
    try
    {
        solution = KnapsackSolver.Solve(problem);
    }
    catch (InvalidOperationException ex)
    {
        Console.Error.WriteLine($"Ошибка решения: {ex.Message}");
        return 3;
    }

    // ------ Шаг 4: вывод результата (п. 3.1.3 ТЗ) ------
    Console.WriteLine("=== РЕЗУЛЬТАТ ===");
    Console.WriteLine($"Максимальная суммарная ценность: OPT({problem.N}, {problem.B}) = {solution.MaxValue}");
    Console.WriteLine(solution.Chosen.Count > 0
        ? $"Выбранные предметы: {string.Join(", ", solution.Chosen)}"
        : "Выбранные предметы: нет");
    Console.WriteLine($"Суммарный объём: {solution.TotalVolume}");
    Console.WriteLine($"Суммарная ценность: {solution.TotalValue}");

    // Шаг 4 (продолжение): по флагу --verbose печатаются таблицы Шагов 1–2.
    if (verbose)
    {
        PrintOptTable(solution.Opt, problem.N, problem.B);
        PrintXTable(solution.X, problem.N, problem.B);
    }

    return 0;
}

// Печать таблицы OPT(k, b): строки k = 0..n, столбцы b = 0..B.
static void PrintOptTable(int[,] opt, int n, int B)
{
    Console.WriteLine();
    Console.WriteLine($"Таблица OPT(k, b) (строки k = 0..{n}, столбцы b = 0..{B}):");
    for (int k = 0; k <= n; k++)
    {
        var cells = new List<string>(B + 1);
        for (int b = 0; b <= B; b++)
            cells.Add(opt[k, b].ToString());
        Console.WriteLine($"  k = {k}: {string.Join(" ", cells)}");
    }
}

// Печать таблицы признаков x(k, b): строки k = 1..n, столбцы b = 0..B.
static void PrintXTable(bool[,] x, int n, int B)
{
    Console.WriteLine();
    Console.WriteLine($"Таблица x(k, b) (строки k = 1..{n}, столбцы b = 0..{B}):");
    for (int k = 1; k <= n; k++)
    {
        var cells = new List<string>(B + 1);
        for (int b = 0; b <= B; b++)
            cells.Add(x[k, b] ? "1" : "0");
        Console.WriteLine($"  k = {k}: {string.Join(" ", cells)}");
    }
}

// Справка по использованию программы.
static void PrintUsage()
{
    Console.WriteLine("""
        Использование:
          dotnet run -- <файл.json> [--verbose]   чтение данных из JSON-файла
          dotnet run -- --demo [--verbose]        встроенный пример 1 из ТЗ
          dotnet run -- [--verbose]               чтение JSON из стандартного ввода
          dotnet run -- --test                    запуск модульных тестов
          dotnet run -- --help                    справка

        Параметры:
          --verbose, -v   дополнительно вывести таблицы OPT(k, b) и x(k, b)

        Формат входного JSON:
          { "n": 3, "B": 5, "v": [2, 3, 4], "c": [3, 4, 5] }

        где n — количество предметов (n ≥ 1), B — вместимость рюкзака (B ≥ 0),
        v — объёмы предметов (v_i ≥ 0), c — ценности предметов (c_i ≥ 0).
        """);
}
