using System.Globalization;
using System.Text;
using LR7;

// ЛР7: Венгерский алгоритм для задачи о назначениях.
// Запуск из корня SAiIO:
//   dotnet run --project LR7\LR7.csproj
// Без аргументов открывается меню выбора входных данных.

Console.OutputEncoding = new UTF8Encoding(false);
CultureInfo.DefaultThreadCurrentCulture = CultureInfo.InvariantCulture;
CultureInfo.DefaultThreadCurrentUICulture = CultureInfo.InvariantCulture;

return Run(args);

// Разбор аргументов, выбор источника данных, решение и вывод результата.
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

    // Явно заданные режимы без интерактивного меню.
    if (demo)
        return LoadAndRun(InputParser.CreateDemo);

    if (inlineJson is not null)
        return LoadAndRun(() => InputParser.LoadFromJson(inlineJson));

    if (filePath is not null)
        return LoadAndRun(() => InputParser.LoadFromFile(filePath));

    if (!forceMenu && Console.IsInputRedirected)
        return LoadAndRun(() => InputParser.LoadFromJson(Console.In.ReadToEnd()));

    // Нет аргументов и ввод не перенаправлен — интерактивное меню.
    return RunInteractive();
}

// Загрузка данных и запуск решения с единой обработкой ошибок ввода.
static int LoadAndRun(Func<double[][]> load)
{
    try
    {
        return RunMatrix(load());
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

// Решение задачи и вывод результата по уже загруженной матрице.
static int RunMatrix(double[][] matrix)
{
    PrintMatrix(matrix);

    var solver = new HungarianSolver();
    AssignmentResult result = solver.Solve(matrix);

    PrintIterations(result);
    PrintResult(result);
    return 0;
}

// Интерактивное меню: выбор встроенного примера, ручной ввод, файл или случайная матрица.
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

        // Ручной ввод JSON.
        if (choice == examples.Count + 1)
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
        if (choice == examples.Count + 2)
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

        // Случайная матрица.
        if (choice == examples.Count + 3)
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
    Console.WriteLine("=== ЛР7. Венгерский алгоритм (задача о назначениях) ===");
    for (int i = 0; i < examples.Count; i++)
        Console.WriteLine($"  {i + 1}. {examples[i].Name}");

    Console.WriteLine($"  {examples.Count + 1}. Ввести JSON вручную");
    Console.WriteLine($"  {examples.Count + 2}. Загрузить JSON из файла");
    Console.WriteLine($"  {examples.Count + 3}. Случайная матрица n×n");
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

// Чтение пути к JSON-файлу (кавычки, добавленные при перетаскивании файла, срезаются).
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

// Генерация случайной матрицы и её решение.
static void RunRandom()
{
    Console.WriteLine();

    int n = ReadInt("Размер матрицы n (2..15): ", 5, 2, 15);
    int min = ReadInt("Минимальное значение (-1000..1000): ", 0, -1000, 1000);
    int max = ReadInt("Максимальное значение (-1000..1000): ", 9, -1000, 1000);

    if (max < min)
        (min, max) = (max, min);

    double[][] matrix = InputParser.CreateRandom(n, min, max);

    Console.WriteLine();
    Console.WriteLine($"Случайная матрица {n}×{n}, диапазон [{min}; {max}]");
    Console.WriteLine();

    LoadAndRun(() => matrix);
}

// Чтение целого числа с значением по умолчанию и проверкой диапазона.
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

// Печать исходной матрицы с индексами строк и столбцов.
static void PrintMatrix(double[][] matrix)
{
    int n = matrix.Length;
    int width = 3;

    for (int i = 0; i < n; i++)
        for (int j = 0; j < n; j++)
            width = Math.Max(width, FormatNumber(matrix[i][j]).Length);

    Console.WriteLine($"Исходная матрица C ({n}×{n}):");

    Console.Write(new string(' ', width));
    for (int j = 0; j < n; j++)
        Console.Write($"j{j + 1}".PadLeft(width + 1));
    Console.WriteLine();

    for (int i = 0; i < n; i++)
    {
        Console.Write($"i{i + 1}".PadLeft(width));
        for (int j = 0; j < n; j++)
            Console.Write(FormatNumber(matrix[i][j]).PadLeft(width + 1));
        Console.WriteLine();
    }

    Console.WriteLine();
}

// Печать лога итераций.
static void PrintIterations(AssignmentResult result)
{
    foreach (IterationLog log in result.Iterations)
    {
        Console.WriteLine($"Итерация {log.Number}");
        Console.WriteLine($"  α = {FormatArray(log.Alpha)}");
        Console.WriteLine($"  β = {FormatArray(log.Beta)}");
        Console.WriteLine($"  J= = {FormatPairs(log.TightEdges)}");
        Console.WriteLine($"  |M| = {log.MatchingSize}, M = {FormatPairs(log.Matching)}");
        Console.WriteLine($"  I* = {FormatIndexSet(log.IStar)}, J* = {FormatIndexSet(log.JStar)}");
        Console.WriteLine($"  Достижимые из s: {FormatVertices(log.ReachableFromSource)}");

        if (log.Theta is double theta)
        {
            Console.WriteLine($"  θ = {FormatNumber(theta)}");

            if (log.UpdatedAlpha is not null && log.UpdatedBeta is not null)
            {
                Console.WriteLine(
                    $"  После обновления: α = {FormatArray(log.UpdatedAlpha)}, " +
                    $"β = {FormatArray(log.UpdatedBeta)}");
            }
        }
        else
        {
            Console.WriteLine("  θ = —");
            Console.WriteLine("  Алгоритм завершён: |M| = n.");
        }

        Console.WriteLine();
    }
}

// Печать оптимального назначения и минимальной стоимости.
static void PrintResult(AssignmentResult result)
{
    Console.WriteLine("Оптимальные позиции в матрице:");
    Console.WriteLine(
        "  " + string.Join(", ", result.Assignment.Select(p => $"({p.Row + 1}, {p.Col + 1})")));
    Console.WriteLine();
    Console.WriteLine($"Минимальная суммарная стоимость: {FormatNumber(result.TotalCost)}");
    Console.WriteLine();
}

// Форматирование массива потенциалов.
static string FormatArray(IReadOnlyList<double> values)
    => "[" + string.Join(", ", values.Select(FormatNumber)) + "]";

// Форматирование множества позиций (1-based).
static string FormatPairs(IReadOnlyList<(int I, int J)> pairs)
{
    if (pairs.Count == 0)
        return "{}";

    return "{" + string.Join(", ", pairs.Select(p => $"({p.I + 1}, {p.J + 1})")) + "}";
}

// Форматирование множества индексов (1-based).
static string FormatIndexSet(IReadOnlyList<int> indices)
{
    if (indices.Count == 0)
        return "{}";

    return "{" + string.Join(", ", indices.Select(i => (i + 1).ToString(CultureInfo.InvariantCulture))) + "}";
}

// Форматирование вершин G*: u_i и v_j выводятся с 1-based индексами.
static string FormatVertices(IReadOnlyList<string> vertices)
    => "{" + string.Join(", ", vertices.Select(FormatVertex)) + "}";

static string FormatVertex(string vertex)
{
    if (vertex.Length > 1
        && (vertex[0] == 'u' || vertex[0] == 'v')
        && int.TryParse(vertex.AsSpan(1), out int index))
    {
        return $"{vertex[0]}{index + 1}";
    }

    return vertex;
}

// Форматирование числа: целые — без дробной части, дробные — с точкой.
static string FormatNumber(double value)
{
    if (Math.Abs(value) < 1e-12)
        value = 0;

    return value.ToString("0.###", CultureInfo.InvariantCulture);
}

// Справка по использованию программы.
static void PrintUsage()
{
    Console.WriteLine("""
        Использование:
          dotnet run --project LR7\LR7.csproj                    интерактивное меню
          dotnet run --project LR7\LR7.csproj -- --demo          пример из методички
          dotnet run --project LR7\LR7.csproj -- <файл.json>     данные из JSON-файла
          dotnet run --project LR7\LR7.csproj -- --json "<json>" JSON одной строкой
          dotnet run --project LR7\LR7.csproj -- --menu          принудительно показать меню
          dotnet run --project LR7\LR7.csproj -- --help          справка

        Формат входного JSON:
          {
            "matrix": [
              [7, 2, 1, 9, 4],
              [9, 6, 9, 5, 5],
              ...
            ]
          }

        Матрица должна быть квадратной, элементы — целыми числами.
        Если ввод перенаправлен (pipe), JSON читается из stdin.
        """);
}
