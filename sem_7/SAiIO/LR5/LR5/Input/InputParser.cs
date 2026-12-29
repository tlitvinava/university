using System.Text.Json;

namespace LR5;

// Ошибка некорректных входных данных (формат JSON, диапазоны вершин, контур и т.п.).
public sealed class InputDataException : Exception
{
    public InputDataException(string message)
        : base(message)
    {
    }
}

// Разбор входных данных задачи из JSON-файла, stdin или встроенного примера.
// Шаг 1 общего плана решения (см. Program.cs).
//
// Формат JSON (вершины нумеруются с 1):
//   {
//     "n": 6,                                  количество вершин (n ≥ 2)
//     "m": 6,                                  количество дуг (m ≥ 0)
//     "edges": [[1, 2, 3], [1, 3, 2]],         дуги [u, v, w]: из u в v длиной w ≥ 0
//     "s": 1,                                  начальная вершина
//     "t": 5                                   конечная вершина (s ≠ t)
//   }
public static class InputParser
{
    private static readonly JsonSerializerOptions JsonOptions = new()
    {
        PropertyNameCaseInsensitive = true
    };

    // DTO для десериализации JSON-документа.
    private sealed class GraphDto
    {
        public int N { get; set; }
        public int M { get; set; }
        public int[][]? Edges { get; set; }
        public int S { get; set; }
        public int T { get; set; }
    }

    // Чтение JSON-файла с данными задачи.
    public static GraphData LoadFromFile(string path)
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

    // Разбор JSON-строки с проверкой размеров, диапазонов и условия s ≠ t.
    public static GraphData LoadFromJson(string json)
    {
        if (string.IsNullOrWhiteSpace(json))
            throw new InputDataException("Входные данные пусты.");

        GraphDto? dto;
        try
        {
            dto = JsonSerializer.Deserialize<GraphDto>(json, JsonOptions);
        }
        catch (JsonException ex)
        {
            throw new InputDataException($"Некорректный JSON: {ex.Message}");
        }

        if (dto is null)
            throw new InputDataException("Входные данные пусты.");

        if (dto.N < 2)
            throw new InputDataException($"Число вершин n должно быть не меньше 2 (получено {dto.N}).");
        if (dto.M < 0)
            throw new InputDataException($"Число дуг m не может быть отрицательным (получено {dto.M}).");
        if (dto.Edges is null)
            throw new InputDataException("Список дуг отсутствует.");
        if (dto.Edges.Length != dto.M)
            throw new InputDataException(
                $"Заявлено m = {dto.M} дуг, а в списке {dto.Edges.Length}.");

        var edges = new List<Edge>(dto.M);
        for (int i = 0; i < dto.Edges.Length; i++)
        {
            int[]? row = dto.Edges[i];
            if (row is null || row.Length != 3)
                throw new InputDataException(
                    $"Дуга {i + 1} должна задаваться массивом из трёх чисел [u, v, w].");

            int u = row[0], v = row[1], w = row[2];
            if (u < 1 || u > dto.N || v < 1 || v > dto.N)
                throw new InputDataException(
                    $"Дуга {i + 1}: номера вершин должны лежать в диапазоне 1..{dto.N} (получено {u} → {v}).");
            if (w < 0)
                throw new InputDataException(
                    $"Дуга {i + 1}: длина дуги не может быть отрицательной (получено {w}).");

            edges.Add(new Edge(u, v, w));
        }

        if (dto.S < 1 || dto.S > dto.N)
            throw new InputDataException(
                $"Начальная вершина s должна лежать в диапазоне 1..{dto.N} (получено {dto.S}).");
        if (dto.T < 1 || dto.T > dto.N)
            throw new InputDataException(
                $"Конечная вершина t должна лежать в диапазоне 1..{dto.N} (получено {dto.T}).");
        if (dto.S == dto.T)
            throw new InputDataException("Вершины s и t должны быть различны (s = t).");

        return new GraphData(dto.N, edges, dto.S, dto.T);
    }

    // Встроенный пример (см. data/example1.json).
    public static GraphData CreateDemo() => LoadFromJson(
        """
        {
          "n": 6,
          "m": 6,
          "edges": [
            [1, 2, 3],
            [1, 3, 2],
            [2, 4, 5],
            [3, 4, 4],
            [4, 5, 2],
            [2, 5, 10]
          ],
          "s": 1,
          "t": 5
        }
        """);
}
