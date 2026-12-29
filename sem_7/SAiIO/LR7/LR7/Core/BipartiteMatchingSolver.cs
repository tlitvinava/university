namespace LR7;

// Поиск наибольшего паросочетания в двудольном графе методом дополняющих путей.
// Это порт алгоритма из ЛР6:
//   Шаг 1 — построение направленного графа G* (каждое ребро {u, v} → дуга u → v);
//   Шаг 2 — добавление фиктивных вершин s, t и дуг s → u (u ∈ V1), v → t (v ∈ V2);
//   Шаг 3 — поиск (s, t)-пути обходом BFS;
//   Шаг 4 — базовый случай: если t недостижима, паросочетание собирается из обратных дуг V2 → V1;
//   Шаг 5 — модификация пути (удаление первой/последней дуги, разворот промежуточных)
//           и возврат на Шаг 3.
//
// В отличие от ЛР6, результат дополнительно содержит финальный граф G*
// и список вершин, достижимых из s (это нужно на Шаге 6 венгерского алгоритма).
public static class BipartiteMatchingSolver
{
    // Фиктивные вершины: исток s и сток t сети G*.
    public const string Source = "s";
    public const string Sink = "t";

    public static BipartiteMatchingResult Solve(BipartiteGraph graph)
    {
        // Шаг 1 и Шаг 2: строим граф G* (изменяемый, словарь списков смежности).
        var adj = BuildStarGraph(graph);

        int augmentations = 0;

        while (true)
        {
            // Шаг 3: BFS из s; если t недостижима, путь равен null.
            List<(string From, string To)>? path = FindPath(adj);
            if (path is null)
            {
                // Шаг 4 (базовый случай): собираем паросочетание из обратных дуг V2 → V1.
                var matching = ExtractMatching(adj, graph);

                // Сохраняем финальное состояние G* и все вершины, достижимые из s.
                var finalGraph = Snapshot(adj);
                var reachable = BfsReachable(adj, Source);

                return new BipartiteMatchingResult(matching, augmentations, finalGraph, reachable);
            }

            augmentations++;

            // Шаг 5: модификация найденного (s, t)-пути и возврат на Шаг 3.
            ModifyPath(adj, path);
        }
    }

    // Шаги 1–2: строим G* как Dictionary<string, List<string>>.
    private static Dictionary<string, List<string>> BuildStarGraph(BipartiteGraph graph)
    {
        var adj = new Dictionary<string, List<string>>();

        // Заводим ключи для всех вершин: фиктивные s, t и все вершины V1, V2.
        adj[Source] = new List<string>();
        adj[Sink] = new List<string>();
        foreach (string u in graph.V1) adj[u] = new List<string>();
        foreach (string v in graph.V2) adj[v] = new List<string>();

        // Шаг 1: каждое ребро {u, v} (u ∈ V1, v ∈ V2) заменяем на дугу u → v.
        foreach (UndirectedEdge e in graph.Edges)
            adj[e.U].Add(e.V);

        // Шаг 2: добавляем дуги s → u (u ∈ V1) и v → t (v ∈ V2).
        foreach (string u in graph.V1)
            adj[Source].Add(u);
        foreach (string v in graph.V2)
            adj[v].Add(Sink);

        return adj;
    }

    // Шаг 3: BFS из s до t. Возвращает (s, t)-путь списком дуг (From, To) или null.
    private static List<(string From, string To)>? FindPath(Dictionary<string, List<string>> adj)
    {
        var parent = new Dictionary<string, string?>();
        var queue = new Queue<string>();

        parent[Source] = null;
        queue.Enqueue(Source);

        while (queue.Count > 0)
        {
            string current = queue.Dequeue();
            if (current == Sink)
                break; // t достигнута, дальнейший обход не нужен.

            foreach (string next in adj[current])
            {
                if (parent.ContainsKey(next))
                    continue; // вершина уже посещена

                parent[next] = current;
                queue.Enqueue(next);
            }
        }

        if (!parent.ContainsKey(Sink))
            return null; // t недостижима из s.

        // Восстановление пути по предкам: идём от t к s и разворачиваем последовательность.
        var path = new List<(string From, string To)>();
        string node = Sink;
        while (parent[node] is not null)
        {
            string from = parent[node]!;
            path.Add((from, node));
            node = from;
        }

        path.Reverse();
        return path;
    }

    // Шаг 5: модификация найденного (s, t)-пути.
    private static void ModifyPath(
        Dictionary<string, List<string>> adj,
        List<(string From, string To)> path)
    {
        // Путь имеет вид s → u → … → v → t (минимум три дуги):
        // первая дуга выходит из s, последняя входит в t.

        // Удаляем первую дугу (из s) и последнюю дугу (в t).
        var (firstFrom, firstTo) = path[0];
        var (lastFrom, lastTo) = path[^1];
        adj[firstFrom].Remove(firstTo);
        adj[lastFrom].Remove(lastTo);

        // Все промежуточные дуги разворачиваем в противоположном направлении.
        for (int i = 1; i < path.Count - 1; i++)
        {
            var (from, to) = path[i];
            adj[from].Remove(to);
            adj[to].Add(from);
        }
    }

    // Шаг 4: собираем паросочетание из обратных дуг v → u (v ∈ V2, u ∈ V1).
    private static List<UndirectedEdge> ExtractMatching(
        Dictionary<string, List<string>> adj,
        BipartiteGraph graph)
    {
        var v1Set = new HashSet<string>(graph.V1);

        var result = new List<UndirectedEdge>();
        foreach (string v in graph.V2)
            foreach (string u in adj[v])
                if (v1Set.Contains(u))
                    result.Add(new UndirectedEdge(u, v));

        // Детерминированный порядок: по позиции u в V1, затем по позиции v в V2.
        var v1Index = new Dictionary<string, int>();
        for (int i = 0; i < graph.V1.Count; i++) v1Index[graph.V1[i]] = i;
        var v2Index = new Dictionary<string, int>();
        for (int i = 0; i < graph.V2.Count; i++) v2Index[graph.V2[i]] = i;

        result.Sort((a, b) =>
        {
            int cmp = v1Index[a.U].CompareTo(v1Index[b.U]);
            return cmp != 0 ? cmp : v2Index[a.V].CompareTo(v2Index[b.V]);
        });

        return result;
    }

    // Глубокая копия финального графа G*.
    private static IReadOnlyDictionary<string, IReadOnlyList<string>> Snapshot(
        Dictionary<string, List<string>> adj)
    {
        var copy = new Dictionary<string, IReadOnlyList<string>>();
        foreach (var pair in adj)
            copy[pair.Key] = pair.Value.ToArray();
        return copy;
    }

    // Полный BFS из s по финальному G* (не останавливается на t).
    private static IReadOnlyList<string> BfsReachable(
        Dictionary<string, List<string>> adj,
        string start)
    {
        var visited = new HashSet<string> { start };
        var queue = new Queue<string>();
        var order = new List<string>();

        queue.Enqueue(start);
        while (queue.Count > 0)
        {
            string current = queue.Dequeue();
            order.Add(current);

            foreach (string next in adj[current])
                if (visited.Add(next))
                    queue.Enqueue(next);
        }

        return order;
    }
}
