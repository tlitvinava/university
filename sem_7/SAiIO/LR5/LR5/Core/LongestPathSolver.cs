namespace LR5;

// Наидлиннейший (s, t)-путь в ориентированном ациклическом графе.
// Шаг 2 общего плана. Подшаги алгоритма (формулы (1)–(2) документа):
//   2.1) топологическая сортировка, вершины нумеруются v_1..v_n в её порядке;
//   2.2) если s = v_k, t = v_ℓ и k > ℓ — t недостижима;
//   2.3) прямой ход ДП по диапазону v_k..v_ℓ;
//   2.4) анализ OPT(v_ℓ);
//   2.5) обратный ход ДП — восстановление пути по массиву предков x.
public static class LongestPathSolver
{
    // Значение «минус бесконечность»: пути до вершины нет.
    private const long NegInf = long.MinValue;

    public static Solution Solve(GraphData graph)
    {
        // Подшаг 2.1: топологическая сортировка.
        var (order, position) = TopologicalSort.Sort(graph);
        int k = position[graph.S];
        int l = position[graph.T];

        // Подшаг 2.2: проверка порядка s и t в топологическом порядке.
        // k > l — t недостижима из s.
        // k == l невозможно: s != t (проверяется при разборе входа),
        // а позиции различных вершин в топологическом порядке различны.
        if (k > l)
            return Solution.Unreachable();

        // Списки входящих дуг A⁻(v).
        var incoming = new List<Edge>[graph.N + 1];
        for (int v = 1; v <= graph.N; v++)
            incoming[v] = new List<Edge>();
        foreach (Edge e in graph.Edges)
            incoming[e.To].Add(e);

        // Подшаг 2.3: прямой ход ДП.
        // Формула (1): OPT(v_k) = 0.
        var opt = new long[graph.N + 1];
        var x = new int[graph.N + 1];           // x(v) — предыдущая вершина на пути
        var usedEdge = new Edge?[graph.N + 1];  // дуга, на которой достигнут максимум
        Array.Fill(opt, NegInf);
        Array.Fill(x, -1);
        opt[graph.S] = 0;

        // Формула (2): OPT(v_i) = max_{v_t ∈ A⁻(v_i)} (OPT(v_t) + ℓ(v_t, v_i)),
        // максимум берётся только по началам дуг из диапазона {v_k, …, v_ℓ}.
        // Вершины вне диапазона исключаются; если допустимых дуг нет — OPT = -∞.
        foreach (int v in order)
        {
            if (position[v] < k || position[v] > l)
                continue; // вершина вне диапазона [k, ℓ]
            if (v == graph.S)
                continue; // OPT(v_k) уже задан формулой (1)

            foreach (Edge e in incoming[v])
            {
                // Учитываем только дуги, начало которых лежит в диапазоне [k, ℓ].
                if (position[e.From] < k || position[e.From] > l)
                    continue;
                if (opt[e.From] == NegInf)
                    continue; // до начала дуги нет (s, v_t)-пути

                long candidate = opt[e.From] + e.Length;
                if (candidate > opt[v])
                {
                    opt[v] = candidate;
                    x[v] = e.From;
                    usedEdge[v] = e;
                }
            }
        }

        // Подшаг 2.4: анализ результата.
        if (opt[graph.T] == NegInf)
            return Solution.Unreachable();

        // Подшаг 2.5: обратный ход ДП — идём по x от t к s и разворачиваем последовательность.
        var path = new List<int>();
        for (int v = graph.T; v != -1; v = x[v])
            path.Add(v);
        path.Reverse();

        var edgeLengths = new List<int>(path.Count - 1);
        for (int i = 1; i < path.Count; i++)
            edgeLengths.Add(usedEdge[path[i]]!.Length);

        return Solution.Found(opt[graph.T], path, edgeLengths);
    }
}
