using System.Text;
using LR5;

// ЛР5: наидлиннейший (s, t)-путь в ориентированном ациклическом графе (DAG).
// Схема решения задачи (шаги):
//   Шаг 1 — ввод и разбор данных (InputParser): файл / stdin / --demo.
//   Шаг 2 — решение задачи (LongestPathSolver):
//           2.1 топологическая сортировка (TopologicalSort, алгоритм Кана);
//           2.2 проверка порядка s и t в топологическом порядке;
//           2.3 прямой ход ДП по формуле (2) с базой (1);
//           2.4 анализ OPT(t) — достижимость t из s;
//           2.5 обратный ход ДП — восстановление пути по массиву предков.
//   Шаг 3 — вывод результата (PrintResults).
// Варианты запуска: см. --help.

Console.OutputEncoding = new UTF8Encoding(false);

return Run(args);

// Разбор аргументов, ввод данных, решение и вывод результата.
static int Run(string[] args)
{
    bool demo = false;
    string? filePath = null;

    foreach (string arg in args)
    {
        switch (arg)
        {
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

    // Шаг 1: ввод данных — файл, stdin или встроенный пример.
    GraphData graph;
    try
    {
        if (demo)
        {
            graph = InputParser.CreateDemo();
        }
        else if (filePath is not null)
        {
            graph = InputParser.LoadFromFile(filePath);
        }
        else
        {
            if (!Console.IsInputRedirected)
                Console.Error.WriteLine("Введите данные задачи в формате JSON (для завершения ввода — Ctrl+Z, Enter):");
            graph = InputParser.LoadFromJson(Console.In.ReadToEnd());
        }
    }
    catch (InputDataException ex)
    {
        Console.Error.WriteLine($"Ошибка входных данных: {ex.Message}");
        return 1;
    }

    // Шаг 2: решение задачи — подшаги 2.1–2.5 описаны в LongestPathSolver.Solve.
    Solution solution = LongestPathSolver.Solve(graph);

    // Шаг 3: вывод результата.
    PrintResults(solution);
    return 0;
}

// Печать длины наидлиннейшего пути и самого пути (либо сообщения о недостижимости).
static void PrintResults(Solution solution)
{
    if (!solution.Reachable)
    {
        Console.WriteLine("Путь не существует");
        return;
    }

    Console.WriteLine($"Максимальная длина пути: {solution.MaxLength}");
    Console.WriteLine("Путь: " + string.Join(" -> ", solution.Path));
    Console.WriteLine("Длины дуг: " + string.Join(", ", solution.EdgeLengths));
}

// Справка по использованию программы.
static void PrintUsage()
{
    Console.WriteLine("""
        Использование:
          dotnet run -- <файл.json>   чтение данных из JSON-файла
          dotnet run -- --demo        встроенный пример
          dotnet run --               чтение JSON из стандартного ввода
          dotnet run -- --help        справка

        Формат входного JSON (вершины нумеруются с 1):
          {
            "n": 6,
            "m": 6,
            "edges": [[1, 2, 3], [1, 3, 2], [2, 4, 5], [3, 4, 4], [4, 5, 2], [2, 5, 10]],
            "s": 1,
            "t": 5
          }

        где [u, v, w] — дуга из вершины u в вершину v длиной w (w ≥ 0),
        s и t — начальная и конечная вершины (s ≠ t).
        """);
}
