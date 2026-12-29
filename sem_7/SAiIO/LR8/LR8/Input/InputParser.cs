using System.Globalization;
using System.Text.Json;

namespace LR8;

// Ошибка некорректных входных данных (формат JSON, неизвестная вершина и т.п.).
public sealed class InputDataException : Exception
{
    public InputDataException(string message)
        : base(message)
    {
    }
}

// Именованный встроенный пример для интерактивного меню.
public sealed record Example(string Name, string Json);

// Разбор транспортной сети из JSON.
//
// Формат:
//   {
//     "nodes": ["s", "a", "b", "t"],
//     "edges": [
//       { "from": "s", "to": "a", "capacity": 10 }
//     ],
//     "source": "s",
//     "sink": "t"
//   }
//
// Имена вершин могут быть строками или числами.
public static class InputParser
{
    public static FlowNetwork LoadFromFile(string path)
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

    public static FlowNetwork LoadFromJson(string json)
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
                throw new InputDataException("Корневой элемент JSON должен быть объектом.");

            // Читаем вершины и строим отображение "имя -> индекс".
            JsonElement nodesElement = GetRequiredProperty(root, "nodes");
            if (nodesElement.ValueKind != JsonValueKind.Array)
                throw new InputDataException("Поле \"nodes\" должно быть массивом.");

            var nodes = new List<string>();
            var nodeIndex = new Dictionary<string, int>(StringComparer.Ordinal);

            int nodePosition = 0;
            foreach (JsonElement nodeElement in nodesElement.EnumerateArray())
            {
                string name = ReadVertexName(nodeElement, $"nodes[{nodePosition}]");
                if (nodeIndex.ContainsKey(name))
                {
                    throw new InputDataException(
                        $"Вершина \"{name}\" указана в \"nodes\" более одного раза.");
                }

                nodeIndex.Add(name, nodePosition);
                nodes.Add(name);
                nodePosition++;
            }

            if (nodes.Count == 0)
                throw new InputDataException("Поле \"nodes\" не должно быть пустым.");

            // Исток и сток.
            string sourceName = ReadVertexName(GetRequiredProperty(root, "source"), "source");
            string sinkName = ReadVertexName(GetRequiredProperty(root, "sink"), "sink");

            if (!nodeIndex.TryGetValue(sourceName, out int source))
            {
                throw new InputDataException(
                    $"Исток \"{sourceName}\" отсутствует в списке \"nodes\".");
            }

            if (!nodeIndex.TryGetValue(sinkName, out int sink))
            {
                throw new InputDataException(
                    $"Сток \"{sinkName}\" отсутствует в списке \"nodes\".");
            }

            if (source == sink)
                throw new InputDataException("Исток и сток должны быть разными вершинами.");

            // Дуги.
            JsonElement edgesElement = GetRequiredProperty(root, "edges");
            if (edgesElement.ValueKind != JsonValueKind.Array)
                throw new InputDataException("Поле \"edges\" должно быть массивом.");

            var network = new FlowNetwork(nodes, source, sink);

            int edgePosition = 0;
            foreach (JsonElement edgeElement in edgesElement.EnumerateArray())
            {
                string prefix = $"edges[{edgePosition}]";
                if (edgeElement.ValueKind != JsonValueKind.Object)
                    throw new InputDataException($"Элемент {prefix} должен быть объектом.");

                string fromName = ReadVertexName(
                    GetRequiredProperty(edgeElement, "from", prefix),
                    $"{prefix}.from");

                string toName = ReadVertexName(
                    GetRequiredProperty(edgeElement, "to", prefix),
                    $"{prefix}.to");

                JsonElement capacityElement = GetRequiredProperty(edgeElement, "capacity", prefix);

                if (capacityElement.ValueKind != JsonValueKind.Number
                    || !capacityElement.TryGetInt32(out int capacity))
                {
                    throw new InputDataException(
                        $"Поле {prefix}.capacity должно быть целым числом.");
                }

                if (capacity < 0)
                {
                    throw new InputDataException(
                        $"Поле {prefix}.capacity не может быть отрицательным.");
                }

                if (!nodeIndex.TryGetValue(fromName, out int from))
                {
                    throw new InputDataException(
                        $"В дуге {prefix} начальная вершина \"{fromName}\" отсутствует в \"nodes\".");
                }

                if (!nodeIndex.TryGetValue(toName, out int to))
                {
                    throw new InputDataException(
                        $"В дуге {prefix} конечная вершина \"{toName}\" отсутствует в \"nodes\".");
                }

                network.AddEdge(from, to, capacity);
                edgePosition++;
            }

            return network;
        }
    }

    // Генерация случайной сети. Чтобы пример всегда был содержательным,
    // гарантируется цепочка s -> v1 -> ... -> t.
    public static FlowNetwork CreateRandom(
        int vertexCount,
        int maxCapacity,
        double edgeProbability,
        Random? random = null)
    {
        if (vertexCount < 2)
            throw new ArgumentException(
                "Количество вершин должно быть не меньше 2.",
                nameof(vertexCount));
        if (maxCapacity < 1)
            throw new ArgumentException(
                "Максимальная пропускная способность должна быть положительной.",
                nameof(maxCapacity));
        if (edgeProbability < 0 || edgeProbability > 1)
            throw new ArgumentOutOfRangeException(nameof(edgeProbability));

        random ??= Random.Shared;

        var nodes = new List<string> { "s" };
        for (int i = 1; i < vertexCount - 1; i++)
            nodes.Add($"v{i}");
        nodes.Add("t");

        var network = new FlowNetwork(nodes, source: 0, sink: vertexCount - 1);

        // Обязательная цепочка, чтобы сток был достижим.
        for (int i = 0; i < vertexCount - 1; i++)
            network.AddEdge(i, i + 1, random.Next(1, maxCapacity + 1));

        // Дополнительные случайные дуги только вперёд (DAG).
        for (int i = 0; i < vertexCount; i++)
        {
            for (int j = i + 2; j < vertexCount; j++)
            {
                if (random.NextDouble() < edgeProbability)
                    network.AddEdge(i, j, random.Next(1, maxCapacity + 1));
            }
        }

        return network;
    }

    // Поиск свойства без учёта регистра.
    private static JsonElement GetRequiredProperty(
        JsonElement element,
        string propertyName,
        string? context = null)
    {
        if (element.ValueKind != JsonValueKind.Object)
        {
            throw new InputDataException(
                context is null
                    ? "Корневой элемент JSON должен быть объектом."
                    : $"Элемент {context} должен быть объектом.");
        }

        foreach (JsonProperty property in element.EnumerateObject())
        {
            if (string.Equals(property.Name, propertyName, StringComparison.OrdinalIgnoreCase))
                return property.Value;
        }

        throw new InputDataException(
            context is null
                ? $"В JSON отсутствует поле \"{propertyName}\"."
                : $"В элементе {context} отсутствует поле \"{propertyName}\".");
    }

    // Имя вершины: строка или число. Числа нормализуются через InvariantCulture.
    private static string ReadVertexName(JsonElement element, string context)
    {
        switch (element.ValueKind)
        {
            case JsonValueKind.String:
                string? value = element.GetString();
                if (string.IsNullOrWhiteSpace(value))
                {
                    throw new InputDataException(
                        $"Поле {context}: имя вершины не должно быть пустым.");
                }

                return value;

            case JsonValueKind.Number:
                if (element.TryGetInt64(out long integerValue))
                    return integerValue.ToString(CultureInfo.InvariantCulture);

                if (element.TryGetDouble(out double doubleValue))
                    return doubleValue.ToString("R", CultureInfo.InvariantCulture);

                throw new InputDataException(
                    $"Поле {context}: не удалось прочитать числовое имя вершины.");

            default:
                throw new InputDataException(
                    $"Поле {context}: имя вершины должно быть строкой или числом.");
        }
    }

    // Встроенные примеры для интерактивного меню.
    // Первый пример используется командой --demo.
    public static IReadOnlyList<Example> Examples { get; } = new Example[]
    {
        new("Пример из методички (4 вершины)",
            """
            {
              "nodes": ["s", "a", "b", "t"],
              "edges": [
                { "from": "s", "to": "a", "capacity": 10 },
                { "from": "s", "to": "b", "capacity": 5 },
                { "from": "a", "to": "b", "capacity": 15 },
                { "from": "a", "to": "t", "capacity": 10 },
                { "from": "b", "to": "t", "capacity": 10 }
              ],
              "source": "s",
              "sink": "t"
            }
            """),

        new("Сеть с антипараллельными дугами (CLRS)",
            """
            {
              "nodes": ["s", "v1", "v2", "v3", "v4", "t"],
              "edges": [
                { "from": "s", "to": "v1", "capacity": 16 },
                { "from": "s", "to": "v2", "capacity": 13 },
                { "from": "v1", "to": "v2", "capacity": 10 },
                { "from": "v2", "to": "v1", "capacity": 4 },
                { "from": "v1", "to": "v3", "capacity": 12 },
                { "from": "v3", "to": "v2", "capacity": 9 },
                { "from": "v2", "to": "v4", "capacity": 14 },
                { "from": "v4", "to": "v3", "capacity": 7 },
                { "from": "v3", "to": "t", "capacity": 20 },
                { "from": "v4", "to": "t", "capacity": 4 }
              ],
              "source": "s",
              "sink": "t"
            }
            """),

        new("Сеть с параллельными дугами",
            """
            {
              "nodes": ["s", "a", "t"],
              "edges": [
                { "from": "s", "to": "a", "capacity": 4 },
                { "from": "s", "to": "a", "capacity": 6 },
                { "from": "a", "to": "t", "capacity": 7 }
              ],
              "source": "s",
              "sink": "t"
            }
            """),

        new("Числовые имена вершин",
            """
            {
              "nodes": [1, 2, 3, 4],
              "edges": [
                { "from": 1, "to": 2, "capacity": 10 },
                { "from": 1, "to": 3, "capacity": 5 },
                { "from": 2, "to": 3, "capacity": 15 },
                { "from": 2, "to": 4, "capacity": 10 },
                { "from": 3, "to": 4, "capacity": 10 }
              ],
              "source": 1,
              "sink": 4
            }
            """),

        new("Сеть без пути s → t",
            """
            {
              "nodes": ["s", "a", "b", "t"],
              "edges": [
                { "from": "s", "to": "a", "capacity": 5 },
                { "from": "b", "to": "t", "capacity": 5 }
              ],
              "source": "s",
              "sink": "t"
            }
            """),

        new("Сеть с обратной дугой (перераспределение потока)",
            """
            {
              "nodes": ["s", "a", "x", "b", "c", "t"],
              "edges": [
                { "from": "s", "to": "a", "capacity": 1 },
                { "from": "s", "to": "x", "capacity": 1 },
                { "from": "a", "to": "b", "capacity": 1 },
                { "from": "a", "to": "c", "capacity": 1 },
                { "from": "x", "to": "b", "capacity": 1 },
                { "from": "b", "to": "t", "capacity": 1 },
                { "from": "c", "to": "t", "capacity": 1 }
              ],
              "source": "s",
              "sink": "t"
            }
            """),
    };

    // Встроенный пример из методички (см. data/example1.json).
    public static FlowNetwork CreateDemo() => LoadFromJson(Examples[0].Json);
}
