namespace LR8;

// Алгоритм Форда–Фалкерсона в реализации Эдмондса–Карпа.
//
// Поиск дополняющего пути выполняется в ширину (BFS), поэтому каждый раз
// выбирается путь с минимальным числом дуг. Это гарантирует завершение
// алгоритма за O(V * E^2).
public sealed class MaxFlowSolver
{
    private readonly FlowNetwork _network;

    public MaxFlowSolver(FlowNetwork network)
    {
        _network = network ?? throw new ArgumentNullException(nameof(network));
    }

    public MaxFlowResult Solve()
    {
        int source = _network.Source;
        int sink = _network.Sink;

        // Шаг 1. Инициализация.
        // Остаточная сеть уже построена в FlowNetwork: для каждой исходной
        // дуги есть прямая дуга с Capacity = c и обратная с Capacity = 0,
        // поток по всем дугам равен нулю.
        var steps = new List<FlowStep>();
        int totalFlow = 0;
        int iteration = 0;

        while (true)
        {
            // Шаг 2. Ищем дополняющий (s,t)-путь в остаточной сети с помощью BFS.
            (int[] parentVertex, int[] parentEdge) = Bfs(source, sink);

            // Шаг 3. Если сток недостижим, алгоритм завершён.
            if (parentVertex[sink] == -1)
                break;

            // Восстанавливаем путь по массивам родителей.
            List<PathEdge> path = BuildPath(parentVertex, parentEdge, source, sink);

            // Шаг 4. Δ — минимальная остаточная пропускная способность на пути.
            int delta = path.Min(edge => edge.ResidualBefore);
            if (delta <= 0)
            {
                throw new InvalidOperationException(
                    "Внутренняя ошибка: величина Δ должна быть положительной.");
            }

            // Шаг 5. Увеличиваем поток вдоль пути на Δ:
            // уменьшаем остаточную способность прямой дуги и увеличиваем
            // остаточную способность обратной.
            foreach (PathEdge pathEdge in path)
            {
                Edge edge = _network.EdgesFrom(pathEdge.From)[pathEdge.EdgeIndex];
                Edge reverse = _network.EdgesFrom(edge.To)[edge.ReverseIndex];

                edge.Flow += delta;
                reverse.Flow -= delta;
            }

            totalFlow += delta;
            iteration++;

            steps.Add(new FlowStep(iteration, path, delta, totalFlow));
        }

        // Дополнительный BFS без раннего выхода: получаем все вершины,
        // достижимые из истока в остаточной сети. Это поясняет шаг 3.
        var (reachableParent, _) = Bfs(source, stopAt: null);
        int[] reachableVertices = Enumerable.Range(0, _network.Nodes.Count)
            .Where(vertex => reachableParent[vertex] != -1)
            .ToArray();

        // Поток по исходной дуге = поток по её прямой дуге в остаточной сети.
        EdgeFlowResult[] edgeFlows = _network.OriginalEdges
            .Select(edge => new EdgeFlowResult(
                edge.From,
                edge.To,
                edge.Capacity,
                edge.Flow))
            .ToArray();

        return new MaxFlowResult(totalFlow, steps, edgeFlows, reachableVertices);
    }

    // BFS по остаточной сети.
    // parentVertex[v] — вершина, из которой пришли в v;
    // parentEdge[v]   — индекс дуги в списке смежности parentVertex[v].
    private (int[] ParentVertex, int[] ParentEdge) Bfs(int source, int? stopAt)
    {
        int vertexCount = _network.Nodes.Count;

        int[] parentVertex = new int[vertexCount];
        int[] parentEdge = new int[vertexCount];
        Array.Fill(parentVertex, -1);
        Array.Fill(parentEdge, -1);

        var queue = new Queue<int>();
        parentVertex[source] = source;
        queue.Enqueue(source);

        while (queue.Count > 0)
        {
            int from = queue.Dequeue();
            IReadOnlyList<Edge> edges = _network.EdgesFrom(from);

            for (int edgeIndex = 0; edgeIndex < edges.Count; edgeIndex++)
            {
                Edge edge = edges[edgeIndex];

                // Переходим только по дугам с положительной остаточной
                // пропускной способностью.
                if (edge.ResidualCapacity <= 0)
                    continue;

                int to = edge.To;
                if (parentVertex[to] != -1)
                    continue;

                parentVertex[to] = from;
                parentEdge[to] = edgeIndex;

                // Для поиска дополняющего пути можно остановиться сразу
                // после обнаружения стока: BFS уже нашёл кратчайший путь.
                if (stopAt is int target && to == target)
                    return (parentVertex, parentEdge);

                queue.Enqueue(to);
            }
        }

        return (parentVertex, parentEdge);
    }

    // Восстановление пути от стока к истоку по массивам родителей.
    private List<PathEdge> BuildPath(
        int[] parentVertex,
        int[] parentEdge,
        int source,
        int sink)
    {
        var path = new List<PathEdge>();

        int current = sink;
        while (current != source)
        {
            int previous = parentVertex[current];
            if (previous < 0)
                throw new InvalidOperationException("Не удалось восстановить дополняющий путь.");

            int edgeIndex = parentEdge[current];
            Edge edge = _network.EdgesFrom(previous)[edgeIndex];

            path.Add(new PathEdge(
                From: previous,
                To: current,
                EdgeIndex: edgeIndex,
                ResidualBefore: edge.ResidualCapacity,
                IsReverse: edge.IsReverse));

            current = previous;
        }

        path.Reverse();
        return path;
    }
}
