namespace LR5;

// Топологическая сортировка (алгоритм Кана) и проверка ацикличности графа.
// Подшаг 2.1 общего плана решения (см. Program.cs).
public static class TopologicalSort
{
    // Возвращает пару (Order, Position):
    //   Order[i]     — вершина, стоящая на i-м месте топологического порядка (0-based);
    //   Position[v]  — номер вершины v в топологическом порядке (0-based).
    // Если граф содержит контур, бросается InputDataException.
    public static (int[] Order, int[] Position) Sort(GraphData graph)
    {
        int n = graph.N;

        // Списки смежности и полустепени захода.
        var outAdj = new List<int>[n + 1];
        var indegree = new int[n + 1];
        for (int v = 1; v <= n; v++)
            outAdj[v] = new List<int>();

        foreach (Edge e in graph.Edges)
        {
            outAdj[e.From].Add(e.To);
            indegree[e.To]++;
        }

        // Очередь: изначально все вершины с нулевой полустепенью захода.
        var queue = new Queue<int>();
        for (int v = 1; v <= n; v++)
            if (indegree[v] == 0)
                queue.Enqueue(v);

        var order = new int[n];
        int count = 0;
        while (queue.Count > 0)
        {
            int v = queue.Dequeue();
            order[count++] = v;
            foreach (int to in outAdj[v])
                if (--indegree[to] == 0)
                    queue.Enqueue(to);
        }

        // Если обработаны не все вершины — в графе есть контур.
        if (count != n)
            throw new InputDataException("Граф содержит контур: топологическая сортировка невозможна.");

        // Позиции вершин в топологическом порядке.
        var position = new int[n + 1];
        for (int i = 0; i < n; i++)
            position[order[i]] = i;

        return (order, position);
    }
}
