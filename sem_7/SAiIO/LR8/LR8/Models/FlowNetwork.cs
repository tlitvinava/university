namespace LR8;

// Исходная дуга сети вместе со ссылкой на прямую дугу остаточной сети.
// Через ForwardEdge.Flow получаем итоговый поток по исходной дуге.
public sealed record OriginalEdge(int From, int To, int Capacity, Edge ForwardEdge)
{
    public int Flow => ForwardEdge.Flow;

    public int ResidualCapacity => ForwardEdge.ResidualCapacity;
}

// Транспортная сеть: имена вершин, исток, сток и списки смежности
// остаточной сети.
public sealed class FlowNetwork
{
    private readonly List<List<Edge>> _adjacency;
    private readonly List<OriginalEdge> _originalEdges = new();

    public IReadOnlyList<string> Nodes { get; }

    public int Source { get; }

    public int Sink { get; }

    public IReadOnlyList<OriginalEdge> OriginalEdges => _originalEdges;

    public FlowNetwork(IReadOnlyList<string> nodes, int source, int sink)
    {
        if (nodes is null)
            throw new ArgumentNullException(nameof(nodes));
        if (nodes.Count == 0)
            throw new ArgumentException("Список вершин не должен быть пустым.", nameof(nodes));
        if (source < 0 || source >= nodes.Count)
            throw new ArgumentOutOfRangeException(nameof(source));
        if (sink < 0 || sink >= nodes.Count)
            throw new ArgumentOutOfRangeException(nameof(sink));
        if (source == sink)
            throw new ArgumentException("Исток и сток должны быть разными вершинами.");

        Nodes = nodes.ToArray();
        Source = source;
        Sink = sink;

        _adjacency = new List<List<Edge>>(Nodes.Count);
        for (int i = 0; i < Nodes.Count; i++)
            _adjacency.Add(new List<Edge>());
    }

    // Список дуг остаточной сети, выходящих из вершины.
    public IReadOnlyList<Edge> EdgesFrom(int vertex)
    {
        if (vertex < 0 || vertex >= _adjacency.Count)
            throw new ArgumentOutOfRangeException(nameof(vertex));

        return _adjacency[vertex];
    }

    // Добавление исходной дуги from -> to с пропускной способностью capacity.
    //
    // Шаг 1 алгоритма: создаём прямую дугу с capacity и обратную с нулём.
    public void AddEdge(int from, int to, int capacity)
    {
        if (from < 0 || from >= Nodes.Count)
            throw new ArgumentOutOfRangeException(nameof(from));
        if (to < 0 || to >= Nodes.Count)
            throw new ArgumentOutOfRangeException(nameof(to));
        if (capacity < 0)
            throw new ArgumentOutOfRangeException(
                nameof(capacity),
                "Пропускная способность не может быть отрицательной.");

        int originalEdgeIndex = _originalEdges.Count;

        int forwardIndex = _adjacency[from].Count;
        int reverseIndex = _adjacency[to].Count;

        // Для петли from == to прямая и обратная дуги попадут в один список,
        // поэтому обратная окажется на следующей позиции.
        if (from == to)
            reverseIndex = forwardIndex + 1;

        var forward = new Edge(
            to: to,
            capacity: capacity,
            reverseIndex: reverseIndex,
            isReverse: false,
            originalEdgeIndex: originalEdgeIndex);

        var reverse = new Edge(
            to: from,
            capacity: 0,
            reverseIndex: forwardIndex,
            isReverse: true,
            originalEdgeIndex: originalEdgeIndex);

        _adjacency[from].Add(forward);
        _adjacency[to].Add(reverse);

        _originalEdges.Add(new OriginalEdge(from, to, capacity, forward));
    }
}
