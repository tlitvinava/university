namespace LR7;

// Результат поиска наибольшего паросочетания (алгоритм ЛР6).
public sealed class BipartiteMatchingResult
{
    // Рёбра паросочетания M.
    public IReadOnlyList<UndirectedEdge> Edges { get; }

    // Мощность паросочетания |M|.
    public int Size => Edges.Count;

    // Число найденных дополняющих путей.
    public int Augmentations { get; }

    // Финальное состояние направленного графа G*.
    public IReadOnlyDictionary<string, IReadOnlyList<string>> FinalGraph { get; }

    // Все вершины, достижимые из истока s в финальном G*.
    public IReadOnlyList<string> ReachableFromSource { get; }

    public BipartiteMatchingResult(
        IReadOnlyList<UndirectedEdge> edges,
        int augmentations,
        IReadOnlyDictionary<string, IReadOnlyList<string>> finalGraph,
        IReadOnlyList<string> reachableFromSource)
    {
        Edges = edges;
        Augmentations = augmentations;
        FinalGraph = finalGraph;
        ReachableFromSource = reachableFromSource;
    }
}
