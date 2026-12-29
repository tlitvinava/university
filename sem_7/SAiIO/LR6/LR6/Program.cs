using System.Text;
using LR6;

// ЛР6: наибольшее паросочетание в двудольном графе (метод дополняющих путей).
// Общая схема решения (шаги):
//   Шаг 1 — ввод и разбор данных (InputParser): файл / stdin / интерактивное меню / --demo.
//   Шаг 2 — решение задачи (MatchingSolver):
//           Шаг 1 методички — построение направленного графа G*;
//           Шаг 2 методички — добавление фиктивных вершин s, t и дуг s→u, v→t;
//           Шаг 3 методички — поиск (s, t)-пути обходом BFS;
//           Шаг 4 методички — базовый случай: сбор паросочетания из обратных дуг V2→V1;
//           Шаг 5 методички — модификация найденного пути и возврат на Шаг 3.
//   Шаг 3 — вывод результата (PrintGraph, PrintResults).
// Варианты запуска: см. --help.

Console.OutputEncoding = new UTF8Encoding(false);

return Run(args);

// Разбор аргументов, выбор источника данных, решение и вывод результата.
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

    // Явно заданные режимы без интерактивного меню.
    if (demo)
        return LoadAndRun(InputParser.CreateDemo);

    if (filePath is not null)
        return LoadAndRun(() => InputParser.LoadFromFile(filePath));

    if (Console.IsInputRedirected)
        return LoadAndRun(() => InputParser.LoadFromJson(Console.In.ReadToEnd()));

    // Нет аргументов и ввод не перенаправлен — интерактивное меню примеров.
    return RunInteractive();
}

// Загрузка данных и запуск решения с единой обработкой ошибок ввода.
static int LoadAndRun(Func<BipartiteGraph> load)
{
    try
    {
        return RunGraph(load());
    }
    catch (InputDataException ex)
    {
        Console.Error.WriteLine($"Ошибка входных данных: {ex.Message}");
        return 1;
    }
}

// Решение задачи и вывод результата по уже загруженному графу.
static int RunGraph(BipartiteGraph graph)
{
    // Печать исходного графа.
    PrintGraph(graph);

    // Шаг 2: решение задачи — шаги 1–5 описаны в MatchingSolver.Solve.
    Matching matching = MatchingSolver.Solve(graph);

    // Шаг 3: вывод результата.
    PrintResults(matching);
    return 0;
}

// Интерактивное меню: выбор встроенного примера или ручной ввод JSON.
static int RunInteractive()
{
    var examples = InputParser.Examples;
    while (true)
    {
        Console.WriteLine();
        Console.WriteLine("Выберите пример:");
        for (int i = 0; i < examples.Count; i++)
            Console.WriteLine($"  {i + 1}. {examples[i].Name}");
        Console.WriteLine($"  {examples.Count + 1}. Ввести JSON вручную");
        Console.WriteLine("  0. Выйти");
        Console.Write("Ваш выбор: ");

        string? line = Console.ReadLine();
        if (line is null)
            return 0; // конец ввода (EOF)

        string trimmed = line.Trim();
        if (trimmed == "0")
            return 0;

        if (int.TryParse(trimmed, out int choice))
        {
            if (choice >= 1 && choice <= examples.Count)
            {
                Console.WriteLine();
                Console.WriteLine($"Пример: {examples[choice - 1].Name}");
                Console.WriteLine();
                LoadAndRun(() => InputParser.LoadFromJson(examples[choice - 1].Json));
                continue;
            }

            if (choice == examples.Count + 1)
            {
                string json = ReadManualJson();
                if (string.IsNullOrWhiteSpace(json))
                    continue;
                LoadAndRun(() => InputParser.LoadFromJson(json));
                continue;
            }
        }

        Console.Error.WriteLine("Некорректный выбор. Введите число из меню.");
    }
}

// Чтение JSON из консоли до пустой строки.
static string ReadManualJson()
{
    Console.WriteLine();
    Console.WriteLine("Введите JSON двудольного графа (завершите ввод пустой строкой):");
    var sb = new StringBuilder();
    while (true)
    {
        string? line = Console.ReadLine();
        if (line is null || string.IsNullOrWhiteSpace(line))
            break;
        sb.AppendLine(line);
    }

    return sb.ToString();
}

// Печать исходного двудольного графа.
static void PrintGraph(BipartiteGraph graph)
{
    Console.WriteLine("Исходный граф:");
    Console.WriteLine($"  V1: {{{string.Join(", ", graph.V1)}}}");
    Console.WriteLine($"  V2: {{{string.Join(", ", graph.V2)}}}");
    string edges = graph.Edges.Count == 0
        ? "(нет)"
        : string.Join(", ", graph.Edges.Select(FormatEdge));
    Console.WriteLine($"  Рёбра: {edges}");
    Console.WriteLine();
}

// Печать наибольшего паросочетания, числа итераций и мощности.
static void PrintResults(Matching matching)
{
    Console.WriteLine($"Найдено дополняющих путей: {matching.Iterations}");
    Console.WriteLine();
    Console.WriteLine("Наибольшее паросочетание:");
    Console.WriteLine($"  Результат: [{string.Join(", ", matching.Edges.Select(FormatEdge))}]");
    Console.WriteLine($"  Мощность: {matching.Size}");
}

// Формат ребра {u, v}.
static string FormatEdge(UndirectedEdge e) => $"{{{e.U}, {e.V}}}";

// Справка по использованию программы.
static void PrintUsage()
{
    Console.WriteLine("""
        Использование:
          dotnet run --                   интерактивный выбор примера
          dotnet run -- <файл.json>       чтение данных из JSON-файла
          dotnet run -- --demo            встроенный пример из методички
          dotnet run -- --help            справка

        Формат входного JSON:
          {
            "V1": ["a", "b", "c"],
            "V2": ["x", "y", "z"],
            "edges": [["a", "x"], ["a", "y"], ["b", "x"], ...]
          }

        где V1 и V2 — доли двудольного графа (вершины — строки или числа),
        edges — рёбра [u, v] с u ∈ V1, v ∈ V2.
        """);
}
