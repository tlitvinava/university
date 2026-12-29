using LR2.Models;
using LR2.Utils;

namespace LR2.Core;

public sealed class GomorySolver
{
    public const int DefaultMaxIterations = 50;

    private readonly Logger? _logger;
    private readonly int _maxSimplexIterations;

    public GomorySolver(Logger? logger = null, int maxSimplexIterations = SimplexSolver.DefaultMaxIterations)
    {
        _logger = logger;
        _maxSimplexIterations = maxSimplexIterations;
    }

    public SolveResult SolveOnce(ProblemData problem)
    {
        var result = new SolveResult { OriginalVariableCount = problem.N, Iterations = 1 };
        FractionProblem current = FractionProblem.FromProblem(problem);

        LpSolution lp = SolveRelaxation(problem, current, result, useReadySolution: true);

        // ---------------- Шаг 2: статус решения ЛП ----------------
        _logger?.LogStep2();
        if (!lp.IsOptimal)
        {
            _logger?.LogStatus(lp.Status switch
            {
                LpStatus.Infeasible => LpStatusName.Infeasible,
                LpStatus.Unbounded => LpStatusName.Unbounded,
                _ => LpStatusName.IterationLimitReached
            });
            _logger?.Log($"  {SolveResult.InfeasibleOrUnboundedMessage}");
            result.Outcome = SolveOutcome.InfeasibleOrUnbounded;
            return result;
        }

        // ---------------- Шаг 3: целочисленность плана ----------------
        _logger?.LogStep3();
        if (lp.IsInteger(problem.N))
        {
            _logger?.LogIntegerPlan();
            _logger?.LogPlan(lp.X, lp.ObjectiveValue);
            result.Outcome = SolveOutcome.IntegerOptimal;
            result.Solution = OriginalPlan(lp.X, problem.N);
            result.ObjectiveValue = lp.ObjectiveValue;
            return result;
        }

        // ---------------- Шаги 4-11: отсечение Гомори ----------------
        _logger?.LogStep4();
        _logger?.LogFractionalComponents(lp.X, problem.N);
        GomoryCut cut = BuildCut(current, lp, result);
        result.Outcome = SolveOutcome.CutGenerated;
        result.Cut = cut;
        result.Cuts.Add(cut);
        return result;
    }

    public SolveResult SolveFull(ProblemData problem, int maxIterations = DefaultMaxIterations)
    {
        var result = new SolveResult { OriginalVariableCount = problem.N };
        FractionProblem current = FractionProblem.FromProblem(problem);

        for (int iteration = 1; iteration <= maxIterations; iteration++)
        {
            _logger?.LogGomoryIterationStart(iteration, current.N, current.M, current.OriginalVariableCount);

            LpSolution lp = SolveRelaxation(problem, current, result, useReadySolution: iteration == 1);
            if (!lp.IsOptimal)
            {
                _logger?.LogStep2();
                _logger?.Log($"  {SolveResult.InfeasibleOrUnboundedMessage}");
                result.Outcome = SolveOutcome.InfeasibleOrUnbounded;
                result.LpSolution = lp;
                result.Iterations = iteration;
                return result;
            }

            if (lp.IsInteger(problem.N))
            {
                _logger?.LogStep3();
                _logger?.LogIntegerPlan();
                _logger?.LogPlan(lp.X, lp.ObjectiveValue);
                result.Outcome = SolveOutcome.IntegerOptimal;
                result.Solution = OriginalPlan(lp.X, problem.N);
                result.ObjectiveValue = lp.ObjectiveValue;
                result.LpSolution = lp;
                result.Iterations = iteration;
                _logger?.LogGomoryIterationsDone(iteration);
                return result;
            }

            _logger?.LogStep4();
            _logger?.LogFractionalComponents(lp.X, current.OriginalVariableCount);
            GomoryCut cut = BuildCut(current, lp, result);
            result.Cuts.Add(cut);

            current = current.WithCut(cut);
            cut.SlackIndex = current.N - 1;
            _logger?.LogCutAdded(current.N);
        }

        _logger?.LogGomoryIterationLimit(maxIterations);
        result.Outcome = SolveOutcome.IterationLimitReached;
        result.Iterations = maxIterations;
        return result;
    }

    private static Fraction[] OriginalPlan(Fraction[] x, int originalCount) =>
        x.Take(originalCount).ToArray();

    private LpSolution SolveRelaxation(ProblemData problem, FractionProblem current, SolveResult result, bool useReadySolution)
    {
        LpSolution lp;
        if (useReadySolution && problem.ReadySolution is not null && problem.ReadyBasis is not null)
        {
            _logger?.LogReadySolutionUsed();
            _logger?.Log($"  x̄ = {F.Vec(problem.ReadySolution)}");
            _logger?.Log($"  B = ({string.Join(", ", problem.ReadyBasis.Select(v => v + 1))})");
            lp = new LpSolution
            {
                Status = LpStatus.Optimal,
                X = problem.ReadySolution,
                ObjectiveValue = Matrix.Dot(current.C, problem.ReadySolution),
                Basis = problem.ReadyBasis
            };
        }
        else
        {
            _logger?.LogStep1();
            lp = new SimplexSolver(_logger, _maxSimplexIterations).Solve(current);
        }

        result.LpSolution = lp;
        result.SimplexIterations = lp.Iterations;
        return lp;
    }

    private GomoryCut BuildCut(FractionProblem problem, LpSolution lp, SolveResult result)
    {
        Fraction[,] a = problem.A;
        Fraction[] b = problem.B;

        // При rank(A) < m ограничения зависимы: используем каноническую систему B^(−1)(A x = b)
        if (lp.Basis.Length != problem.M)
        {
            _logger?.Log(
                $"  Внимание: rank(A) = {lp.Basis.Length} < m = {problem.M}, часть ограничений избыточна; " +
                "используется каноническая система B^(−1)(A x = b)");
            a = lp.CanonicalA ?? throw new InvalidOperationException("Каноническая система ограничений не построена");
            b = lp.CanonicalB ?? throw new InvalidOperationException("Каноническая система ограничений не построена");
        }

        int[] basis = (int[])lp.Basis.Clone();
        Array.Sort(basis);
        return GomoryCutBuilder.Build(a, b, lp.X, basis, problem.OriginalVariableCount, _logger);
    }
}
