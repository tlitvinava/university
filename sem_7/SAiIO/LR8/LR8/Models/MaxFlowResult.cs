namespace LR8;

// Итоговый поток по исходной дуге.
public sealed record EdgeFlowResult(int From, int To, int Capacity, int Flow)
{
    public int Residual => Capacity - Flow;
}

// Полный результат работы алгоритма.
public sealed class MaxFlowResult
{
    public int MaxFlow { get; }

    public IReadOnlyList<FlowStep> Steps { get; }

    public IReadOnlyList<EdgeFlowResult> EdgeFlows { get; }

    // Вершины, достижимые из истока в остаточной сети после завершения.
    public IReadOnlyList<int> ReachableFromSource { get; }

    public MaxFlowResult(
        int maxFlow,
        IEnumerable<FlowStep> steps,
        IEnumerable<EdgeFlowResult> edgeFlows,
        IEnumerable<int> reachableFromSource)
    {
        MaxFlow = maxFlow;
        Steps = steps.ToArray();
        EdgeFlows = edgeFlows.ToArray();
        ReachableFromSource = reachableFromSource.ToArray();
    }
}
