using System.Text.Json;

namespace LR6;

// Ошибка некорректных входных данных (формат JSON, неверные доли, дубли и т.п.).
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
// Шаг 1 общего плана решения (см. Program.cs).
//
// Формат JSON:
//   {
//     "V1": ["a", "b", "c"],                  левая доля (строки или числа)
//     "V2": ["x", "y", "z"],                  правая доля (строки или числа)
//     "edges": [["a", "x"], ["b", "y"], ...]  рёбра [u, v], u ∈ V1, v ∈ V2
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
        public JsonElement V1 { get; set; }
        public JsonElement V2 { get; set; }
        public JsonElement Edges { get; set; }
    }

    // Чтение JSON-файла с данными задачи.
    public static BipartiteGraph LoadFromFile(string path)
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

    // Разбор JSON-строки с проверкой долей, рёбер и отсутствия дублей.
    public static BipartiteGraph LoadFromJson(string json)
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

        var v1 = ReadVertexList(dto.V1, "V1");
        var v2 = ReadVertexList(dto.V2, "V2");

        // Проверка: доли не пересекаются.
        var v2Set = new HashSet<string>(v2);
        foreach (string u in v1)
            if (v2Set.Contains(u))
                throw new InputDataException($"Вершина \"{u}\" входит одновременно в V1 и V2.");

        var edges = ReadEdges(dto.Edges, new HashSet<string>(v1), v2Set);

        return new BipartiteGraph(v1, v2, edges);
    }

    // Чтение списка вершин одной доли с проверкой уникальности и допустимых типов.
    private static List<string> ReadVertexList(JsonElement element, string fieldName)
    {
        if (element.ValueKind != JsonValueKind.Array)
            throw new InputDataException($"Поле {fieldName} должно быть массивом вершин.");

        var result = new List<string>();
        var seen = new HashSet<string>();
        foreach (JsonElement item in element.EnumerateArray())
        {
            string key = ToVertexKey(item, fieldName);
            if (key == MatchingSolver.Source || key == MatchingSolver.Sink)
                throw new InputDataException(
                    $"Имя вершины \"{key}\" зарезервировано для фиктивных вершин s и t.");
            if (!seen.Add(key))
                throw new InputDataException($"Вершина \"{key}\" повторяется в {fieldName}.");
            result.Add(key);
        }

        return result;
    }

    // Приведение JSON-значения вершины к строковому ключу (строки как есть, числа — их запись).
    private static string ToVertexKey(JsonElement element, string fieldName)
    {
        return element.ValueKind switch
        {
            JsonValueKind.String => element.GetString()!,
            JsonValueKind.Number => element.GetRawText(),
            _ => throw new InputDataException(
                $"Вершины в поле {fieldName} должны быть строками или числами.")
        };
    }

    // Чтение списка рёбер [u, v] с проверкой принадлежности долям и отсутствия дублей.
    private static List<UndirectedEdge> ReadEdges(
        JsonElement element,
        HashSet<string> v1Set,
        HashSet<string> v2Set)
    {
        if (element.ValueKind != JsonValueKind.Array)
            throw new InputDataException("Поле edges должно быть массивом рёбер.");

        var result = new List<UndirectedEdge>();
        var seen = new HashSet<(string, string)>();
        int i = 1;

        foreach (JsonElement item in element.EnumerateArray())
        {
            if (item.ValueKind != JsonValueKind.Array)
                throw new InputDataException(
                    $"Ребро {i} должно задаваться массивом [u, v] из двух элементов.");

            JsonElement[] pair = item.EnumerateArray().ToArray();
            if (pair.Length != 2)
                throw new InputDataException(
                    $"Ребро {i} должно задаваться массивом [u, v] из двух элементов.");

            string u = ToVertexKey(pair[0], "edges");
            string v = ToVertexKey(pair[1], "edges");

            if (!v1Set.Contains(u))
                throw new InputDataException($"Ребро {i}: вершина \"{u}\" отсутствует в V1.");
            if (!v2Set.Contains(v))
                throw new InputDataException($"Ребро {i}: вершина \"{v}\" отсутствует в V2.");
            if (!seen.Add((u, v)))
                throw new InputDataException($"Ребро {i}: ребро {{{u}, {v}}} повторяется.");

            result.Add(new UndirectedEdge(u, v));
            i++;
        }

        return result;
    }

    // Встроенные примеры для интерактивного выбора (для --demo берётся первый).
    public static IReadOnlyList<Example> Examples { get; } = new Example[]
    {
        new("Пример из методички (мощность 3)",
            """
            {
              "V1": ["a", "b", "c"],
              "V2": ["x", "y", "z"],
              "edges": [
                ["a", "x"],
                ["a", "y"],
                ["b", "x"],
                ["b", "y"],
                ["c", "x"],
                ["c", "y"],
                ["c", "z"]
              ]
            }
            """),
        new("Полный двудольный граф K2,2 (мощность 2)",
            """
            {
              "V1": ["a", "b"],
              "V2": ["x", "y"],
              "edges": [
                ["a", "x"],
                ["a", "y"],
                ["b", "x"],
                ["b", "y"]
              ]
            }
            """),
        new("Одно ребро (мощность 1)",
            """
            {
              "V1": ["a"],
              "V2": ["x"],
              "edges": [
                ["a", "x"]
              ]
            }
            """),
        new("Числовые вершины (мощность 2)",
            """
            {
              "V1": [1, 2],
              "V2": [3, 4],
              "edges": [
                [1, 3],
                [2, 4]
              ]
            }
            """),
        new("Звезда — одна вершина слева (мощность 1)",
            """
            {
              "V1": ["a"],
              "V2": ["x", "y", "z"],
              "edges": [
                ["a", "x"],
                ["a", "y"],
                ["a", "z"]
              ]
            }
            """),
        new("Граф без рёбер (мощность 0)",
            """
            {
              "V1": ["a", "b"],
              "V2": ["x", "y"],
              "edges": []
            }
            """),
    };

    // Встроенный пример из методички (см. data/example1.json).
    public static BipartiteGraph CreateDemo() => LoadFromJson(Examples[0].Json);
}
