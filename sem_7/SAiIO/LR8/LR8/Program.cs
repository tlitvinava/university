using System.Globalization;
using System.Text;
using LR8;

// ЛР8: максимальный поток в транспортной сети (алгоритм Эдмондса–Карпа).
//
// Запуск из каталога LR8:
//   dotnet run --project LR8\LR8.csproj
//
// Из корня SAiIO:
//   dotnet run --project LR8\LR8\LR8.csproj
//
// Без аргументов открывается меню выбора входных данных.

Console.OutputEncoding = new UTF8Encoding(false);
CultureInfo.DefaultThreadCurrentCulture = CultureInfo.InvariantCulture;
CultureInfo.DefaultThreadCurrentUICulture = CultureInfo.InvariantCulture;

return Run(args);

// Разбор аргументов командной строки и выбор источника данных.
static int Run(string[] args)
{
    bool demo = false;
    bool forceMenu = false;
    string? filePath = null;
    string? inlineJson = null;

    for (int k = 0; k < args.Length; k++)
    {
        string arg = args[k];
        switch (arg)
        {
            case "--demo":
                demo = true;
                break;

            case "--menu":
                forceMenu = true;
                break;

            case "--help" or "-h":
                PrintUsage();
                return 0;

            case "--json":
                if (k + 1 >= args.Length)
                {
                    Console.Error.WriteLine("После --json требуется JSON-строка.");
                    return 1;
                }

                inlineJson = args[++k];
                break;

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

    if (demo)
        return LoadAndRun(InputParser.CreateDemo);

    if (inlineJson is not null)
        return LoadAndRun(() => InputParser.LoadFromJson(inlineJson));

    if (filePath is not null)
        return LoadAndRun(() => InputParser.LoadFromFile(filePath));

    // При перенаправленном вводе читаем JSON из stdin.
    if (!forceMenu && Console.IsInputRedirected)
        return LoadAndRun(() => InputParser.LoadFromJson(Console.In.ReadToEnd()));

    return RunInteractive();
}

// Загрузка сети и запуск решения с единой обработкой ошибок.
static int LoadAndRun(Func<FlowNetwork> load)
{
    try
    {
        FlowNetwork network = load();
        return RunNetwork(network);
    }
    catch (InputDataException ex)
    {
        Console.Error.WriteLine($"Ошибка входных данных: {ex.Message}");
        return 1;
    }
    catch (Exception ex) when (ex is InvalidOperationException or ArgumentException)
    {
        Console.Error.WriteLine($"Ошибка решения: {ex.Message}");
        return 1;
    }
}

// Решение уже загруженной сети и вывод результата.
static int RunNetwork(FlowNetwork network)
{
    PrintInitialGraph(network);

    var solver = new MaxFlowSolver(network);
    MaxFlowResult result = solver.Solve();

    PrintSteps(network, result);
    PrintResult(network, result);
    return 0;
}

// Интерактивное меню: встроенные примеры, ручной JSON, файл, случайная сеть.
static int RunInteractive()
{
    IReadOnlyList<Example> examples = InputParser.Examples;

    while (true)
    {
        PrintMenu(examples);

        string? line = Console.ReadLine();
        if (line is null)
            return 0; // конец ввода (EOF)

        string trimmed = line.Trim();
        if (trimmed == "0")
            return 0;

        if (!int.TryParse(trimmed, out int choice))
        {
            Console.Error.WriteLine("Некорректный выбор. Введите число из меню.");
            continue;
        }

        // Встроенные примеры.
        if (choice >= 1 && choice <= examples.Count)
        {
            Example example = examples[choice - 1];
            Console.WriteLine();
            Console.WriteLine($"Пример: {example.Name}");
            Console.WriteLine();

            LoadAndRun(() => InputParser.LoadFromJson(example.Json));
            Pause();
            continue;
        }

        int manualChoice = examples.Count + 1;
        int fileChoice = examples.Count + 2;
        int randomChoice = examples.Count + 3;

        // Ручной ввод JSON.
        if (choice == manualChoice)
        {
            string json = ReadManualJson();
            if (string.IsNullOrWhiteSpace(json))
            {
                Console.WriteLine("Ввод отменён.");
                continue;
            }

            Console.WriteLine();
            LoadAndRun(() => InputParser.LoadFromJson(json));
            Pause();
            continue;
        }

        // Загрузка из файла.
        if (choice == fileChoice)
        {
            string? path = ReadFilePath();
            if (path is null)
            {
                Console.WriteLine("Ввод отменён.");
                continue;
            }

            Console.WriteLine();
            LoadAndRun(() => InputParser.LoadFromFile(path));
            Pause();
            continue;
        }

        // Случайная сеть.
        if (choice == randomChoice)
        {
            RunRandom();
            Pause();
            continue;
        }

        Console.Error.WriteLine("Некорректный выбор. Введите число из меню.");
    }
}

// Печать меню.
static void PrintMenu(IReadOnlyList<Example> examples)
{
    Console.WriteLine();
    Console.WriteLine("=== ЛР8. Максимальный поток: выбор данных ===");

    for (int i = 0; i < examples.Count; i++)
        Console.WriteLine($"  {i + 1}. {examples[i].Name}");

    Console.WriteLine($"  {examples.Count + 1}. Ввести JSON вручную");
    Console.WriteLine($"  {examples.Count + 2}. Загрузить JSON из файла");
    Console.WriteLine($"  {examples.Count + 3}. Случайная сеть");
    Console.WriteLine("  0. Выход");
    Console.Write("Ваш выбор: ");
}

// Чтение JSON из консоли до пустой строки.
static string ReadManualJson()
{
    Console.WriteLine();
    Console.WriteLine("Введите JSON (завершите ввод пустой строкой):");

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

// Чтение пути к JSON-файлу (кавычки, добавленные при перетаскивании, срезаются).
static string? ReadFilePath()
{
    Console.WriteLine();
    Console.Write("Путь к JSON-файлу: ");

    string? line = Console.ReadLine();
    if (line is null)
        return null;

    string path = line.Trim().Trim('"');
    return string.IsNullOrWhiteSpace(path) ? null : path;
}

// Генерация случайной сети и её решение.
static void RunRandom()
{
    Console.WriteLine();

    int vertexCount = ReadInt("Количество вершин n (3..12): ", 6, 3, 12);
    int maxCapacity = ReadInt("Максимальная пропускная способность (1..100): ", 20, 1, 100);
    int probability = ReadInt("Вероятность дополнительной дуги, % (0..100): ", 35, 0, 100);

    FlowNetwork network = InputParser.CreateRandom(
        vertexCount,
        maxCapacity,
        probability / 100.0);

    Console.WriteLine();
    Console.WriteLine(
        $"Случайная сеть: {vertexCount} вершин, " +
        $"пропускные способности 1..{maxCapacity}, p = {probability}%");
    Console.WriteLine();

    RunNetwork(network);
}

// Чтение целого числа со значением по умолчанию и проверкой диапазона.
static int ReadInt(string prompt, int defaultValue, int min, int max)
{
    while (true)
    {
        Console.Write(prompt);

        string? line = Console.ReadLine();
        if (line is null)
            return defaultValue;

        string trimmed = line.Trim();
        if (trimmed.Length == 0)
            return defaultValue;

        if (int.TryParse(trimmed, out int value) && value >= min && value <= max)
            return value;

        Console.WriteLine($"Введите целое число от {min} до {max}.");
    }
}

// Пауза перед возвратом в меню.
static void Pause()
{
    Console.WriteLine();
    Console.Write("Нажмите Enter, чтобы вернуться в меню...");
    Console.ReadLine();
}

// Печать исходного графа и его пропускных способностей.
static void PrintInitialGraph(FlowNetwork network)
{
    Console.WriteLine("=== ЛР8. Максимальный поток (алгоритм Эдмондса–Карпа) ===");
    Console.WriteLine();
    Console.WriteLine("Исходный граф:");
    Console.WriteLine($"  Вершины: {string.Join(", ", network.Nodes)}");
    Console.WriteLine($"  Исток: {network.Nodes[network.Source]}");
    Console.WriteLine($"  Сток:  {network.Nodes[network.Sink]}");
    Console.WriteLine("  Дуги:");

    if (network.OriginalEdges.Count == 0)
    {
        Console.WriteLine("    (нет дуг)");
    }
    else
    {
        foreach (OriginalEdge edge in network.OriginalEdges)
        {
            Console.WriteLine(
                $"    {network.Nodes[edge.From]} -> {network.Nodes[edge.To]} : {edge.Capacity}");
        }
    }

    Console.WriteLine();
}

// Печать всех дополняющих путей и промежуточных значений.
static void PrintSteps(FlowNetwork network, MaxFlowResult result)
{
    foreach (FlowStep step in result.Steps)
    {
        Console.WriteLine(
            $"Шаг 2. BFS: найден дополняющий путь {step.Number}: " +
            FormatPath(network, step.Path));

        Console.WriteLine("  Остаточные пропускные способности дуг пути:");
        foreach (PathEdge pathEdge in step.Path)
        {
            string suffix = pathEdge.IsReverse ? " (обратная дуга)" : "";
            Console.WriteLine(
                $"    {network.Nodes[pathEdge.From]} -> {network.Nodes[pathEdge.To]} : " +
                $"{pathEdge.ResidualBefore}{suffix}");
        }

        Console.WriteLine($"Шаг 4. Δ = min(...) = {step.Delta}");
        Console.WriteLine($"Шаг 5. Поток вдоль пути увеличен на {step.Delta}.");
        Console.WriteLine($"  Текущий суммарный поток: {step.TotalFlow}");
        Console.WriteLine();
    }

    Console.WriteLine(
        $"Шаг 2. BFS: вершина {network.Nodes[network.Sink]} " +
        $"недостижима из {network.Nodes[network.Source]}.");
    Console.WriteLine("Шаг 3. Дополняющий путь не существует. Алгоритм завершён.");
    Console.WriteLine(
        $"  Достижимые из {network.Nodes[network.Source]} вершины: " +
        FormatVertexSet(network, result.ReachableFromSource));
    Console.WriteLine();
}

// Печать максимального потока и итоговых потоков по исходным дугам.
static void PrintResult(FlowNetwork network, MaxFlowResult result)
{
    Console.WriteLine($"Максимальный поток: {result.MaxFlow}");
    Console.WriteLine();
    Console.WriteLine("Итоговые потоки по исходным дугам:");

    if (result.EdgeFlows.Count == 0)
    {
        Console.WriteLine("  (нет дуг)");
    }
    else
    {
        foreach (EdgeFlowResult edge in result.EdgeFlows)
        {
            Console.WriteLine(
                $"  {network.Nodes[edge.From]} -> {network.Nodes[edge.To]} : " +
                $"{edge.Flow} / {edge.Capacity} (остаток {edge.Residual})");
        }
    }

    int sourceOut = result.EdgeFlows
        .Where(edge => edge.From == network.Source)
        .Sum(edge => edge.Flow);

    int sourceIn = result.EdgeFlows
        .Where(edge => edge.To == network.Source)
        .Sum(edge => edge.Flow);

    int sinkIn = result.EdgeFlows
        .Where(edge => edge.To == network.Sink)
        .Sum(edge => edge.Flow);

    int sinkOut = result.EdgeFlows
        .Where(edge => edge.From == network.Sink)
        .Sum(edge => edge.Flow);

    Console.WriteLine();
    Console.WriteLine(
        $"Проверка: чистый поток из истока = {sourceOut - sourceIn}, " +
        $"чистый поток в сток = {sinkIn - sinkOut}.");
    Console.WriteLine();
}

// Форматирование пути: s -> a -> t.
static string FormatPath(FlowNetwork network, IReadOnlyList<PathEdge> path)
{
    if (path.Count == 0)
        return "(путь пуст)";

    var sb = new StringBuilder();
    sb.Append(network.Nodes[path[0].From]);

    foreach (PathEdge edge in path)
        sb.Append(" -> ").Append(network.Nodes[edge.To]);

    return sb.ToString();
}

// Форматирование множества вершин.
static string FormatVertexSet(FlowNetwork network, IReadOnlyList<int> vertices)
{
    if (vertices.Count == 0)
        return "{}";

    return "{" + string.Join(", ", vertices.Select(vertex => network.Nodes[vertex])) + "}";
}

// Справка по использованию программы.
static void PrintUsage()
{
    Console.WriteLine("""
        Использование:
          dotnet run --project LR8\LR8.csproj                    интерактивное меню
          dotnet run --project LR8\LR8.csproj -- --demo          пример из методички
          dotnet run --project LR8\LR8.csproj -- <файл.json>     данные из JSON-файла
          dotnet run --project LR8\LR8.csproj -- --json "<json>" JSON одной строкой
          dotnet run --project LR8\LR8.csproj -- --menu          принудительно показать меню
          dotnet run --project LR8\LR8.csproj -- --help          справка

        Из корня SAiIO путь к проекту: LR8\LR8\LR8.csproj.

        Формат входного JSON:
          {
            "nodes": ["s", "a", "b", "t"],
            "edges": [
              { "from": "s", "to": "a", "capacity": 10 }
            ],
            "source": "s",
            "sink": "t"
          }

        Имена вершин могут быть строками или числами.
        Пропускные способности — целые неотрицательные числа.
        Если ввод перенаправлен (pipe), JSON читается из stdin.
        """);
}
