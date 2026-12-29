namespace LR6;

// Результат поиска наибольшего паросочетания в двудольном графе.
public sealed class Matching
{
    // Рёбра паросочетания {u, v} (u ∈ V1, v ∈ V2), отсортированы детерминированно.
    public IReadOnlyList<UndirectedEdge> Edges { get; }

    // Число найденных дополняющих путей (итераций алгоритма).
    public int Iterations { get; }

    // Мощность паросочетания — число рёбер в нём.
    public int Size => Edges.Count;

    public Matching(IReadOnlyList<UndirectedEdge> edges, int iterations)
    {
        Edges = edges;
        Iterations = iterations;
    }
}
