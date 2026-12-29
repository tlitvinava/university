using System.Text.Json;
using LR4.Models;

namespace LR4.Input;

// Ошибка некорректных входных данных (JSON, значения, размерности массивов и т.п.).
public sealed class InputDataException : Exception
{
    public InputDataException(string message)
        : base(message)
    {
    }
}

// Загрузка данных задачи из JSON-файла, stdin или встроенного примера.
public static class InputParser
{
    private static readonly JsonSerializerOptions JsonOptions = new()
    {
        PropertyNameCaseInsensitive = true
    };

    // DTO для десериализации JSON-документа { "n": .., "B": .., "v": [..], "c": [..] }.
    private sealed class ProblemDto
    {
        public int? N { get; set; }
        public int? B { get; set; }
        public int[]? V { get; set; }
        public int[]? C { get; set; }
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

    // Разбор JSON-строки с проверкой n ≥ 1, B ≥ 0 и корректности массивов v и c.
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
        if (dto.N is null)
            throw new InputDataException("Поле n (количество предметов) отсутствует.");
        if (dto.B is null)
            throw new InputDataException("Поле B (вместимость рюкзака) отсутствует.");
        if (dto.V is null)
            throw new InputDataException("Массив объёмов v отсутствует.");
        if (dto.C is null)
            throw new InputDataException("Массив ценностей c отсутствует.");

        // Ошибки значений (n, B, отрицательные v_i/c_i, длины массивов) конвертируются
        // в InputDataException, чтобы обработка входа была единой.
        try
        {
            return new ProblemData(dto.N.Value, dto.B.Value, dto.V, dto.C);
        }
        catch (ArgumentException ex)
        {
            // Убираем служебный суффикс "(Parameter '...')" из сообщения ArgumentException.
            string message = ex.Message;
            int parameterIndex = message.LastIndexOf(" (Parameter ", StringComparison.Ordinal);
            if (parameterIndex >= 0)
                message = message[..parameterIndex];

            throw new InputDataException(message);
        }
    }

    // Встроенный пример 1 из ТЗ: n = 3, B = 5, v = (2, 3, 4), c = (3, 4, 5).
    public static ProblemData CreateDemo() => LoadFromJson(
        """
        {
          "n": 3,
          "B": 5,
          "v": [2, 3, 4],
          "c": [3, 4, 5]
        }
        """);
}
