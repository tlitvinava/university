namespace LR7;

// Неориентированное ребро двудольного графа {u, v}, где u ∈ V1, v ∈ V2.
public sealed record UndirectedEdge(string U, string V);

// Исходный двудольный граф G = (V1 ∪ V2, E).
// Вершины представлены строками: u0, u1, ... и v0, v1, ...
public sealed class BipartiteGraph
{
    public IReadOnlyList<string> V1 { get; }

    public IReadOnlyList<string> V2 { get; }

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
