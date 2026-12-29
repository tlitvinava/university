namespace LR7;

// Подробности одной итерации венгерского алгоритма.
public sealed class IterationLog
{
    public int Number { get; }

    // Значения α и β на начало итерации.
    public IReadOnlyList<double> Alpha { get; }
    public IReadOnlyList<double> Beta { get; }

    // Множество J= — рёбра, для которых α_i + β_j = c_ij.
    public IReadOnlyList<(int I, int J)> TightEdges { get; }

    // Найденное паросочетание M.
    public IReadOnlyList<(int I, int J)> Matching { get; }

    public int MatchingSize { get; }

    // Множества I* и J* — вершины u_i и v_j, достижимые из s.
    public IReadOnlyList<int> IStar { get; }
    public IReadOnlyList<int> JStar { get; }

    // Полный список вершин, достижимых из s (включая s).
    public IReadOnlyList<string> ReachableFromSource { get; }

    // θ на итерации; null для финальной итерации, где |M| = n.
    public double? Theta { get; }

    // Значения α и β после обновления (null для финальной итерации).
    public IReadOnlyList<double>? UpdatedAlpha { get; }
    public IReadOnlyList<double>? UpdatedBeta { get; }

    public IterationLog(
        int number,
        IEnumerable<double> alpha,
        IEnumerable<double> beta,
        IEnumerable<(int I, int J)> tightEdges,
        IEnumerable<(int I, int J)> matching,
        int matchingSize,
        IEnumerable<int> iStar,
        IEnumerable<int> jStar,
        IEnumerable<string> reachableFromSource,
        double? theta,
        IEnumerable<double>? updatedAlpha,
        IEnumerable<double>? updatedBeta)
    {
        Number = number;
        Alpha = alpha.ToArray();
        Beta = beta.ToArray();
        TightEdges = tightEdges.ToArray();
        Matching = matching.ToArray();
        MatchingSize = matchingSize;
        IStar = iStar.ToArray();
        JStar = jStar.ToArray();
        ReachableFromSource = reachableFromSource.ToArray();
        Theta = theta;
        UpdatedAlpha = updatedAlpha?.ToArray();
        UpdatedBeta = updatedBeta?.ToArray();
    }
}
