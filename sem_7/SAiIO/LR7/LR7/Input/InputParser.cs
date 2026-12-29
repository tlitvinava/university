using System.Text.Json;

namespace LR7;

// Ошибка некорректных входных данных (формат JSON, не квадратная матрица и т.п.).
public sealed class InputDataException : Exception
{
    public InputDataException(string message)
        : base(message)
    {
    }
}

// Именованный встроенный пример для интерактивного выбора.
public sealed record Example(string Name, string Json);

// Разбор входных данных задачи из JSON-файла, stdin или встроенного примера.
//
// Формат JSON:
//   {
//     "matrix": [
//       [7, 2, 1, 9, 4],
//       [9, 6, 9, 5, 5],
//       ...
//     ]
//   }
public static class InputParser
{
    // Чтение JSON-файла с данными задачи.
    public static double[][] LoadFromFile(string path)
    {
        string json;
        try
        {
            json = File.ReadAllText(path);
        }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException)
        {
            throw new InputDataException($"Не удалось прочитать файл \"{path}\": {ex.Message}");
        }

        return LoadFromJson(json);
    }

    // Разбор JSON-строки с проверкой квадратности и целочисленности матрицы.
    public static double[][] LoadFromJson(string json)
    {
        if (string.IsNullOrWhiteSpace(json))
            throw new InputDataException("Входные данные пусты.");

        JsonDocument document;
        try
        {
            document = JsonDocument.Parse(json);
        }
        catch (JsonException ex)
        {
            throw new InputDataException($"Некорректный JSON: {ex.Message}");
        }

        using (document)
        {
            JsonElement root = document.RootElement;
            if (root.ValueKind != JsonValueKind.Object)
                throw new InputDataException(
                    "Корневой элемент JSON должен быть объектом с полем \"matrix\".");

            JsonElement matrixElement = default;
            bool found = false;
            foreach (JsonProperty property in root.EnumerateObject())
            {
                if (string.Equals(property.Name, "matrix", StringComparison.OrdinalIgnoreCase))
                {
                    matrixElement = property.Value;
                    found = true;
                    break;
                }
            }

            if (!found)
                throw new InputDataException("В JSON отсутствует поле \"matrix\".");

            if (matrixElement.ValueKind != JsonValueKind.Array)
                throw new InputDataException("Поле \"matrix\" должно быть массивом строк.");

            JsonElement[] rows = matrixElement.EnumerateArray().ToArray();
            int n = rows.Length;
            if (n == 0)
                throw new InputDataException("Матрица не должна быть пустой.");

            var matrix = new double[n][];
            for (int i = 0; i < n; i++)
            {
                if (rows[i].ValueKind != JsonValueKind.Array)
                    throw new InputDataException($"Строка {i + 1} матрицы должна быть массивом.");

                JsonElement[] values = rows[i].EnumerateArray().ToArray();
                if (values.Length != n)
                    throw new InputDataException(
                        $"Матрица должна быть квадратной: в строке {i + 1} " +
                        $"{values.Length} элементов, ожидалось {n}.");

                matrix[i] = new double[n];
                for (int j = 0; j < n; j++)
                    matrix[i][j] = ReadInteger(values[j], i, j);
            }

            return matrix;
        }
    }

    // Чтение одного элемента матрицы: допускаются целые числа и целые double-значения.
    private static double ReadInteger(JsonElement element, int i, int j)
    {
        if (element.ValueKind != JsonValueKind.Number)
            throw new InputDataException(
                $"Элемент ({i + 1}, {j + 1}) должен быть целым числом.");

        if (element.TryGetInt32(out int intValue))
            return intValue;

        if (element.TryGetDouble(out double doubleValue)
            && Math.Abs(doubleValue - Math.Round(doubleValue)) < 1e-9)
        {
            return Math.Round(doubleValue);
        }

        throw new InputDataException(
            $"Элемент ({i + 1}, {j + 1}) должен быть целым числом.");
    }

    // Генерация случайной целочисленной квадратной матрицы.
    public static double[][] CreateRandom(int n, int min, int max, Random? random = null)
    {
        if (n <= 0)
            throw new ArgumentException("Размер матрицы должен быть положительным.", nameof(n));
        if (max < min)
            throw new ArgumentException("Максимальное значение не может быть меньше минимального.");

        random ??= Random.Shared;
        var matrix = new double[n][];
        for (int i = 0; i < n; i++)
        {
            matrix[i] = new double[n];
            for (int j = 0; j < n; j++)
                matrix[i][j] = random.Next(min, max + 1);
        }

        return matrix;
    }

    // Встроенные примеры для интерактивного выбора (для --demo берётся первый).
    public static IReadOnlyList<Example> Examples { get; } = new Example[]
    {
        new("Матрица из методички (5×5)",
            """
            {
              "matrix": [
                [7, 2, 1, 9, 4],
                [9, 6, 9, 5, 5],
                [3, 8, 3, 1, 8],
                [7, 9, 4, 2, 2],
                [8, 4, 7, 4, 8]
              ]
            }
            """),
        new("Простой пример 3×3",
            """
            {
              "matrix": [
                [2, 3, 3],
                [3, 2, 3],
                [3, 3, 2]
              ]
            }
            """),
        new("Пример с отрицательными стоимостями",
            """
            {
              "matrix": [
                [-2, 1, 0],
                [1, -3, 2],
                [0, 2, -1]
              ]
            }
            """),
    };

    // Встроенный пример из методички (см. data/example1.json).
    public static double[][] CreateDemo() => LoadFromJson(Examples[0].Json);
}
