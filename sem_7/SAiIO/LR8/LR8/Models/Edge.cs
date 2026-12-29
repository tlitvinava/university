namespace LR8;

// Дуга остаточной сети.
//
// Для каждой исходной дуги u -> v создаются две дуги:
//   * прямая  u -> v: Capacity = c, Flow = 0;
//   * обратная v -> u: Capacity = 0, Flow = 0.
//
// После проталкивания потока величины Δ по прямой дуге:
//   прямая.Flow += Δ, обратная.Flow -= Δ.
// Поэтому остаточная пропускная способность прямой дуги равна
// Capacity - Flow, а обратной — 0 - Flow (то есть накопленному потоку).
public sealed class Edge
{
    // Вершина, в которую ведёт дуга.
    public int To { get; }

    // Исходная пропускная способность дуги (0 для обратной дуги).
    public int Capacity { get; }

    // Поток по дуге. Для обратной дуги хранится отрицательным.
    public int Flow { get; set; }

    // Индекс обратной дуги в списке смежности вершины To.
    public int ReverseIndex { get; }

    // Признак обратной дуги остаточной сети.
    public bool IsReverse { get; }

    // Номер исходной дуги (для итогового вывода).
    public int OriginalEdgeIndex { get; }

    public Edge(
        int to,
        int capacity,
        int reverseIndex,
        bool isReverse,
        int originalEdgeIndex)
    {
        To = to;
        Capacity = capacity;
        ReverseIndex = reverseIndex;
        IsReverse = isReverse;
        OriginalEdgeIndex = originalEdgeIndex;
    }

    // Остаточная пропускная способность: именно это значение проверяет BFS.
    public int ResidualCapacity => Capacity - Flow;
}
