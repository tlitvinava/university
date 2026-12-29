using LR3;

namespace LR3.Tests;

// Тесты прямого и обратного ходов ДП, граничных случаев и сверки с полным перебором.
public class BellmanSolverTests
{
    // --- Пример из документа (п. 5.4 ТЗ): P = 3, Q = 3 ---

    [Fact]
    public void DocumentExample_OptimalProfitAndAllocation()
    {
        var problem = InputLoader.CreateDemo();

        Solution solution = BellmanSolver.Solve(problem);

        Assert.Equal(4, solution.MaxProfit);
        Assert.Equal(2, solution.Allocation[1]);
        Assert.Equal(0, solution.Allocation[2]);
        Assert.Equal(1, solution.Allocation[3]);
    }

    [Fact]
    public void DocumentExample_MatricesBAndC()
    {
        var problem = InputLoader.CreateDemo();

        (int[,] b, int[,] c) = BellmanSolver.ForwardPass(problem);

        // B(3, 2) = 3: в ТЗ указано 4 (опечатка — подтверждается матрицей C: C(3, 2) = 1).
        int[,] expectedB =
        {
            { 0, 0, 0, 0 },
            { 0, 1, 2, 3 },
            { 0, 1, 2, 3 },
            { 0, 2, 3, 4 },
        };

        // Матрица C совпадает с документом (строка 0 не используется).
        int[,] expectedC =
        {
            { 0, 0, 0, 0 },
            { 0, 1, 2, 3 },
            { 0, 0, 0, 0 },
            { 0, 1, 1, 1 },
        };

        AssertMatricesEqual(expectedB, b, problem.P, problem.Q);
        AssertMatricesEqual(expectedC, c, problem.P, problem.Q);
    }

    // --- Граничные случаи (требование 5.3 ТЗ) ---

    [Fact]
    public void SingleAgent_P1_ReceivesEntireResource()
    {
        // Единственный агент, немонотонная прибыль: B(1, q) = A(1, q), получает всё — x1 = Q.
        int[,] a =
        {
            { 0, 0, 0, 0, 0, 0 },
            { 0, 1, 4, 4, 4, 2 },
        };
        var problem = new ProblemData(1, 5, a);

        Solution solution = BellmanSolver.Solve(problem);

        Assert.Equal(2, solution.MaxProfit);
        Assert.Equal(5, solution.Allocation[1]);

        for (int q = 0; q <= problem.Q; q++)
            Assert.Equal(a[1, q], solution.B[1, q]);
    }

    [Fact]
    public void ZeroResources_Q0_AllAgentsGetZero()
    {
        // Q = 0: все получают 0, прибыль — сумма A(p, 0); размерность A = 4×1.
        int[,] a =
        {
            { 0 },
            { 0 },
            { -2 },
            { 1 },
        };
        var problem = new ProblemData(3, 0, a);

        Solution solution = BellmanSolver.Solve(problem);

        Assert.Equal(-1, solution.MaxProfit);
        Assert.Equal(0, solution.Allocation[1]);
        Assert.Equal(0, solution.Allocation[2]);
        Assert.Equal(0, solution.Allocation[3]);
    }

    // --- Немонотонные и отрицательные функции прибыли ---

    [Fact]
    public void NonMonotonicProfit_OptimalSplitFound()
    {
        // Прибыль первого агента [0,4,7,8,6] убывает после 3 единиц.
        var problem = InputLoader.LoadFromJson(
            """
            { "P": 2, "Q": 4,
              "A": [ [0, 4, 7, 8, 6],
                     [0, 3, 6, 10, 12] ] }
            """);

        Solution solution = BellmanSolver.Solve(problem);

        // Суммы 4: (0,4)=12, (1,3)=14, (2,2)=13, (3,1)=11, (4,0)=6.
        Assert.Equal(14, solution.MaxProfit);
        Assert.Equal(1, solution.Allocation[1]);
        Assert.Equal(3, solution.Allocation[2]);
    }

    [Fact]
    public void NegativeProfits_OptimalAllocationFound()
    {
        // Отрицательные значения прибыли, включая нулевое выделение.
        var problem = InputLoader.LoadFromJson(
            """
            { "P": 3, "Q": 3,
              "A": [ [0, -2, 1, 5],
                     [0, 3, -1, 0],
                     [-1, 0, 2, 4] ] }
            """);

        Solution solution = BellmanSolver.Solve(problem);

        // Перебор: максимум 5 достигается при (0, 1, 2).
        Assert.Equal(5, solution.MaxProfit);
        Assert.Equal(0, solution.Allocation[1]);
        Assert.Equal(1, solution.Allocation[2]);
        Assert.Equal(2, solution.Allocation[3]);
    }

    [Fact]
    public void AllProfitsNegative_ResourceStillFullyDistributed()
    {
        // Ресурс распределяется целиком, даже если вся прибыль отрицательна; A = 3×3.
        int[,] a =
        {
            { 0, 0, 0 },
            { -5, -7, -9 },
            { -3, -4, -6 },
        };
        var problem = new ProblemData(2, 2, a);

        Solution solution = BellmanSolver.Solve(problem);

        Assert.Equal(-11, solution.MaxProfit);
        Assert.Equal(2, solution.Allocation[1] + solution.Allocation[2]);
        Assert.Equal(solution.MaxProfit, ProfitOf(problem, solution));
    }

    // --- Сверка с полным перебором на случайных задачах ---

    [Fact]
    public void RandomInstances_MatchBruteForce()
    {
        var random = new Random(42); // фиксированный seed — тест детерминирован

        for (int iteration = 0; iteration < 30; iteration++)
        {
            int p = random.Next(1, 6);   // P = 1..5
            int q = random.Next(0, 8);   // Q = 0..7

            int[,] a = new int[p + 1, q + 1];
            for (int i = 1; i <= p; i++)
                for (int j = 0; j <= q; j++)
                    a[i, j] = random.Next(-10, 21); // прибыль от −10 до 20

            var problem = new ProblemData(p, q, a);
            Solution solution = BellmanSolver.Solve(problem);

            Assert.Equal(BruteForceMaxProfit(problem), solution.MaxProfit);

            // Распределение корректно: x[p] ∈ [0, Q], сумма = Q, прибыль совпадает.
            int sum = 0;
            for (int agent = 1; agent <= p; agent++)
            {
                Assert.InRange(solution.Allocation[agent], 0, q);
                sum += solution.Allocation[agent];
            }

            Assert.Equal(q, sum);
            Assert.Equal(solution.MaxProfit, ProfitOf(problem, solution));
        }
    }

    // Проверка совпадения матриц по строкам 1..P и столбцам 0..Q.
    private static void AssertMatricesEqual(int[,] expected, int[,] actual, int rows, int cols)
    {
        for (int p = 1; p <= rows; p++)
            for (int q = 0; q <= cols; q++)
                Assert.True(expected[p, q] == actual[p, q],
                    $"Расхождение в [{p}][{q}]: ожидалось {expected[p, q]}, получено {actual[p, q]}");
    }

    // Суммарная прибыль для заданного распределения x.
    private static int ProfitOf(ProblemData problem, Solution solution)
    {
        int profit = 0;
        for (int p = 1; p <= problem.P; p++)
            profit += problem.A[p, solution.Allocation[p]];
        return profit;
    }

    // Полный перебор всех способов раздать Q единиц между P агентами.
    private static int BruteForceMaxProfit(ProblemData problem)
    {
        int best = int.MinValue;
        int acc = 0;

        void Visit(int agent, int remaining)
        {
            if (agent > problem.P)
            {
                if (remaining == 0 && acc > best)
                    best = acc;
                return;
            }

            for (int i = 0; i <= remaining; i++)
            {
                acc += problem.A[agent, i];
                Visit(agent + 1, remaining - i);
                acc -= problem.A[agent, i];
            }
        }

        Visit(1, problem.Q);
        return best;
    }
}
