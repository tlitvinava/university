namespace LR6;

// Неориентированное ребро двудольного графа {u, v}, где u ∈ V1, v ∈ V2.
public sealed record UndirectedEdge(string U, string V);

// Исходный двудольный граф G = (V1 ∪ V2, E).
// Вершины представлены строками: в JSON это строки или числа, числа приводятся к строке.
public sealed class BipartiteGraph
{
    // Левая (первая) доля.
    public IReadOnlyList<string> V1 { get; }

    // Правая (вторая) доля.
    public IReadOnlyList<string> V2 { get; }

    // Рёбра {u, v} (u ∈ V1, v ∈ V2) в исходном порядке.
    public IReadOnlyList<UndirectedEdge> Edges { get; }

    public BipartiteGraph(
        IReadOnlyList<string> v1,
        IReadOnlyList<string> v2,
        IReadOnlyList<UndirectedEdge> edges)
    {
        V1 = v1;
        V2 = v2;
        Edges = edges;
    }
}
