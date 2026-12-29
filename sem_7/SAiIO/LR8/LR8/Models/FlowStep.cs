namespace LR8;

// Дуга дополняющего пути в остаточной сети.
// ResidualBefore — остаточная пропускная способность до проталкивания потока.
public sealed record PathEdge(
    int From,
    int To,
    int EdgeIndex,
    int ResidualBefore,
    bool IsReverse);

// Результат одной итерации алгоритма Эдмондса–Карпа.
public sealed class FlowStep
{
    public int Number { get; }

    public IReadOnlyList<PathEdge> Path { get; }

    public int Delta { get; }

    public int TotalFlow { get; }

    public FlowStep(
        int number,
        IEnumerable<PathEdge> path,
        int delta,
        int totalFlow)
    {
        Number = number;
        Path = path.ToArray();
        Delta = delta;
        TotalFlow = totalFlow;
    }
}
