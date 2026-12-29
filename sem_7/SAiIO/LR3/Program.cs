using LR3;

// ЛР3: задача распределения ресурсов (уравнение Беллмана). Варианты запуска: см. --help.

return Run(args);

// Разбор аргументов, ввод данных, решение и вывод результата.
static int Run(string[] args)
{
    bool verbose = false;
    bool demo = false;
    string? filePath = null;

    foreach (string arg in args)
    {
        switch (arg)
        {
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

    // Ввод данных: файл, stdin или встроенный пример.
    ProblemData problem;
    try
    {
        if (demo)
        {
            problem = InputLoader.CreateDemo();
        }
        else if (filePath is not null)
        {
            problem = InputLoader.LoadFromFile(filePath);
        }
        else
        {
            if (!Console.IsInputRedirected)
                Console.Error.WriteLine("Введите данные задачи в формате JSON (для завершения ввода — Ctrl+Z, Enter):");
            problem = InputLoader.LoadFromJson(Console.In.ReadToEnd());
        }
    }
    catch (InputDataException ex)
    {
        Console.Error.WriteLine($"Ошибка входных данных: {ex.Message}");
        return 1;
    }

    // Прямой и обратный ходы ДП.
    Solution solution = BellmanSolver.Solve(problem);

    // Вывод результата.
    PrintResults(problem, solution, verbose);
    return 0;
}

// Печать прибыли, распределения и (по флагу) матриц B и C.
static void PrintResults(ProblemData problem, Solution solution, bool verbose)
{
    Console.WriteLine($"Максимальная прибыль: {solution.MaxProfit}");
    Console.WriteLine("Оптимальное распределение:");
    for (int p = 1; p <= problem.P; p++)
        Console.WriteLine($"  Агент {p}: {solution.Allocation[p]} {Pluralize(solution.Allocation[p])}");

    if (!verbose)
        return;

    Console.WriteLine();
    Console.WriteLine($"Матрица B (строки — агенты 1..{problem.P}, столбцы — q = 0..{problem.Q}):");
    PrintMatrix(solution.B, problem.P, problem.Q);
    Console.WriteLine($"Матрица C (ресурс p-го агента при оптимуме):");
    PrintMatrix(solution.C, problem.P, problem.Q);
}

// Печать матрицы построчно, только строки 1..P.
static void PrintMatrix(int[,] matrix, int rows, int cols)
{
    for (int p = 1; p <= rows; p++)
    {
        var cells = new List<string>(cols + 1);
        for (int q = 0; q <= cols; q++)
            cells.Add(matrix[p, q].ToString());
        Console.WriteLine("  [" + string.Join(", ", cells) + "]");
    }
}

// Склонение существительного «единица» для вывода распределения.
static string Pluralize(int value)
{
    int lastTwo = Math.Abs(value) % 100;
    int last = Math.Abs(value) % 10;

    if (lastTwo is >= 11 and <= 14)
        return "единиц";

    return last switch
    {
        1 => "единица",
        >= 2 and <= 4 => "единицы",
        _ => "единиц"
    };
}

// Справка по использованию программы.
static void PrintUsage()
{
    Console.WriteLine("""
        Использование:
          dotnet run -- <файл.json> [--verbose]   чтение данных из JSON-файла
          dotnet run -- --demo [--verbose]        встроенный пример из документа
          dotnet run -- [--verbose]               чтение JSON из стандартного ввода
          dotnet run -- --help                    справка

        Параметры:
          --verbose, -v   дополнительно вывести матрицы B и C

        Формат входного JSON:
          { "P": 3, "Q": 3, "A": [[0,1,2,3],[0,0,1,2],[0,2,2,3]] }
        """);
}
