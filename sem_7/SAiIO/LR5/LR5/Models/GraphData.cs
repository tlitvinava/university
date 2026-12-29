namespace LR5;

// Дуга ориентированного графа: из вершины From в вершину To с длиной Length ≥ 0.
public sealed record Edge(int From, int To, int Length);

// Входные данные задачи: граф G = (V, A) и две различные вершины s и t.
// Вершины нумеруются с 1 (соглашение зафиксировано во всём проекте).
public sealed class GraphData
{
    public int N { get; }
    public IReadOnlyList<Edge> Edges { get; }
    public int S { get; }
    public int T { get; }

    public GraphData(int n, IReadOnlyList<Edge> edges, int s, int t)
    {
        N = n;
        Edges = edges;
        S = s;
        T = t;
    }
}
