using System.Text.Json;

namespace LR3;

// Ошибка некорректных входных данных (JSON, размерность матрицы и т.п.).
public sealed class InputDataException : Exception
{
    public InputDataException(string message)
        : base(message)
    {
    }
}

// Загрузка данных задачи из JSON-файла, stdin или встроенного примера.
public static class InputLoader
{
    private static readonly JsonSerializerOptions JsonOptions = new()
    {
        PropertyNameCaseInsensitive = true
    };

    // DTO для десериализации JSON-документа { "P": .., "Q": .., "A": [[..]] }.
    private sealed class ProblemDto
    {
        public int P { get; set; }
        public int Q { get; set; }
        public int[][]? A { get; set; }
    }

    // Чтение JSON-файла с данными задачи.
    public static ProblemData LoadFromFile(string path)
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

    // Разбор JSON-строки с проверкой P ≥ 1, Q ≥ 0 и размерности матрицы A.
    public static ProblemData LoadFromJson(string json)
    {
        if (string.IsNullOrWhiteSpace(json))
            throw new InputDataException("Входные данные пусты.");

        ProblemDto? dto;
        try
        {
            dto = JsonSerializer.Deserialize<ProblemDto>(json, JsonOptions);
        }
        catch (JsonException ex)
        {
            throw new InputDataException($"Некорректный JSON: {ex.Message}");
        }

        if (dto is null)
            throw new InputDataException("Входные данные пусты.");

        if (dto.P < 1)
            throw new InputDataException($"Число агентов P должно быть не меньше 1 (получено {dto.P}).");
        if (dto.Q < 0)
            throw new InputDataException($"Количество ресурса Q не должно быть отрицательным (получено {dto.Q}).");
        if (dto.A is null)
            throw new InputDataException("Матрица прибыли A отсутствует.");
        if (dto.A.Length != dto.P)
            throw new InputDataException(
                $"Матрица A должна содержать P = {dto.P} строк, а содержит {dto.A.Length}.");

        int[][] rows = dto.A; // rows[i] — строка прибыли агента i + 1
        for (int i = 0; i < rows.Length; i++)
        {
            if (rows[i] is null)
                throw new InputDataException($"Строка {i + 1} матрицы A отсутствует.");
            if (rows[i].Length != dto.Q + 1)
                throw new InputDataException(
                    $"Строка {i + 1} матрицы A должна содержать Q + 1 = {dto.Q + 1} элементов, а содержит {rows[i].Length}.");
        }

        // Перенос в матрицу с индексацией с 1: строка JSON i → агент i + 1.
        int[,] a = new int[dto.P + 1, dto.Q + 1];
        for (int i = 0; i < dto.P; i++)
            for (int j = 0; j <= dto.Q; j++)
                a[i + 1, j] = rows[i][j];

        return new ProblemData(dto.P, dto.Q, a);
    }

    // Встроенный пример из документа (P = 3, Q = 3).
    public static ProblemData CreateDemo() => LoadFromJson(
        """
        {
          "P": 3,
          "Q": 3,
          "A": [
            [0, 1, 2, 3],
            [0, 0, 1, 2],
            [0, 2, 2, 3]
          ]
        }
        """);
}
