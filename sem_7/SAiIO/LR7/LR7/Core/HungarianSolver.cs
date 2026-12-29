namespace LR7;

// Венгерский алгоритм для задачи о назначениях (шаги 1–11 методички).
public sealed class HungarianSolver
{
    private const double Eps = 1e-9;

    public AssignmentResult Solve(double[][] cost)
    {
        ArgumentNullException.ThrowIfNull(cost);

        int n = cost.Length;
        if (n == 0)
            throw new ArgumentException("Матрица не должна быть пустой.", nameof(cost));

        for (int i = 0; i < n; i++)
        {
            if (cost[i] is null || cost[i].Length != n)
                throw new ArgumentException("Матрица должна быть квадратной.", nameof(cost));
        }

        // Шаг 1: α_i = 0, β_j = min_i c_ij.
        var alpha = new double[n];
        var beta = new double[n];
        for (int j = 0; j < n; j++)
        {
            double min = double.PositiveInfinity;
            for (int i = 0; i < n; i++)
                min = Math.Min(min, cost[i][j]);
            beta[j] = min;
        }

        var logs = new List<IterationLog>();
        int iteration = 0;

        while (true)
        {
            iteration++;
            var alphaBefore = (double[])alpha.Clone();
            var betaBefore = (double[])beta.Clone();

            // Шаг 2: J= — рёбра, где α_i + β_j = c_ij.
            var tightEdges = new List<(int I, int J)>();
            for (int i = 0; i < n; i++)
                for (int j = 0; j < n; j++)
                    if (IsTight(alpha[i], beta[j], cost[i][j]))
                        tightEdges.Add((i, j));

            // Шаги 3–4: граф G и наибольшее паросочетание M (алгоритм ЛР6).
            var graph = BuildGraph(n, tightEdges);
            var matching = BipartiteMatchingSolver.Solve(graph);

            // Шаги 6–7: вершины, достижимые из s, и множества I*, J*.
            var (iStar, jStar) = SplitReachable(matching.ReachableFromSource, n);

            var matchingPairs = matching.Edges
                .Select(e => (I: ParseIndex(e.U), J: ParseIndex(e.V)))
                .OrderBy(p => p.I)
                .ThenBy(p => p.J)
                .ToList();

            // Шаг 5: если |M| = n — решение найдено.
            if (matching.Size == n)
            {
                logs.Add(new IterationLog(
                    iteration,
                    alphaBefore,
                    betaBefore,
                    tightEdges,
                    matchingPairs,
                    matching.Size,
                    iStar,
                    jStar,
                    matching.ReachableFromSource,
                    theta: null,
                    updatedAlpha: null,
                    updatedBeta: null));

                var assignment = matchingPairs.OrderBy(p => p.I).ToList();
                double totalCost = assignment.Sum(p => cost[p.I][p.J]);
                return new AssignmentResult(assignment, totalCost, logs);
            }

            // Шаг 9: θ = min (c_ij - α_i - β_j) / 2 по i ∈ I*, j ∉ J*.
            double theta = ComputeTheta(cost, alpha, beta, iStar, jStar);
            if (!(theta > Eps))
                throw new InvalidOperationException(
                    $"Не удалось вычислить положительное θ (θ = {theta}). " +
                    "Проверьте корректность входной матрицы.");

            // Шаг 8: направления изменения потенциалов.
            var iStarSet = new HashSet<int>(iStar);
            var jStarSet = new HashSet<int>(jStar);

            var alphaBar = new double[n];
            for (int i = 0; i < n; i++)
                alphaBar[i] = iStarSet.Contains(i) ? 1.0 : -1.0;

            var betaBar = new double[n];
            for (int j = 0; j < n; j++)
                betaBar[j] = jStarSet.Contains(j) ? -1.0 : 1.0;

            // Шаг 10: обновление плана двойственной задачи.
            for (int i = 0; i < n; i++)
                alpha[i] += theta * alphaBar[i];
            for (int j = 0; j < n; j++)
                beta[j] += theta * betaBar[j];

            logs.Add(new IterationLog(
                iteration,
                alphaBefore,
                betaBefore,
                tightEdges,
                matchingPairs,
                matching.Size,
                iStar,
                jStar,
                matching.ReachableFromSource,
                theta,
                updatedAlpha: alpha,
                updatedBeta: beta));

            // Шаг 11: переход на Шаг 2.
        }
    }

    private static bool IsTight(double alpha, double beta, double cost)
        => Math.Abs(alpha + beta - cost) < Eps;

    private static BipartiteGraph BuildGraph(int n, IReadOnlyList<(int I, int J)> tightEdges)
    {
        var v1 = new List<string>(n);
        var v2 = new List<string>(n);
        for (int i = 0; i < n; i++) v1.Add($"u{i}");
        for (int j = 0; j < n; j++) v2.Add($"v{j}");

        var edges = new List<UndirectedEdge>(tightEdges.Count);
        foreach (var (i, j) in tightEdges)
            edges.Add(new UndirectedEdge($"u{i}", $"v{j}"));

        return new BipartiteGraph(v1, v2, edges);
    }

    private static (List<int> IStar, List<int> JStar) SplitReachable(
        IReadOnlyList<string> reachable,
        int n)
    {
        var iStar = new List<int>();
        var jStar = new List<int>();

        foreach (string vertex in reachable)
        {
            if (vertex.Length < 2)
                continue;

            if (vertex[0] == 'u'
                && int.TryParse(vertex.AsSpan(1), out int i)
                && i >= 0 && i < n)
            {
                iStar.Add(i);
            }
            else if (vertex[0] == 'v'
                && int.TryParse(vertex.AsSpan(1), out int j)
                && j >= 0 && j < n)
            {
                jStar.Add(j);
            }
        }

        iStar.Sort();
        jStar.Sort();
        return (iStar, jStar);
    }

    private static double ComputeTheta(
        double[][] cost,
        double[] alpha,
        double[] beta,
        IReadOnlyList<int> iStar,
        IReadOnlyList<int> jStar)
    {
        var jStarSet = new HashSet<int>(jStar);
        double theta = double.PositiveInfinity;

        foreach (int i in iStar)
            for (int j = 0; j < cost.Length; j++)
                if (!jStarSet.Contains(j))
                    theta = Math.Min(theta, (cost[i][j] - alpha[i] - beta[j]) / 2.0);

        return theta;
    }

    private static int ParseIndex(string vertex)
        => int.Parse(vertex.AsSpan(1));
}
