using LR1.Core;
using LR1.Input;
using LR1.Models;
using LR1.Utils;

namespace LR1.Tests;

public static class SolverTests
{
    public static void RunAll()
    {
        TestMainExample();
        TestInfeasible();
        TestIntegerOptimal();
        TestFractionalOptimal();
        Console.WriteLine("Все тесты пройдены!");
    }

    /// Тестовый пример из ТЗ: n=2, m=2, c=[1,1], A=[[5,9],[9,5]], b=[63,63]
    /// Ожидаемый результат: x*=[4,4], z=8 (или другой оптимум, напр. [5,3])
    static void TestMainExample()
    {
        Console.WriteLine("=== Тест 1: Пример из ТЗ ===");
        var problem = new ProblemData
        {
            N = 2, M = 2,
            C = [1, 1],
            A = new int[,] { { 5, 9 }, { 9, 5 } },
            B = [63, 63],
            DMinus = [1, 1],
            DPlus = [6, 6]
        };

        var logger = new Logger();
        var solver = new BranchAndBoundSolver(logger);
        var (solution, objValue, feasible) = solver.Solve(problem);

        Console.Write(logger);

        if (!feasible || solution == null)
            throw new Exception("Тест 1 провален: задача несовместна");

        if (objValue != 8)
            throw new Exception($"Тест 1 провален: z={objValue}, ожидалось 8");

        if (solution[0] + solution[1] != 8)
            throw new Exception($"Тест 1 провален: x=[{solution[0]},{solution[1]}], сумма != 8");

        Console.WriteLine($"OK: x=[{solution[0]},{solution[1]}], z={objValue}\n");
    }

    /// <summary>
    /// Несовместная задача: x ≥ 1, но Ax ≤ 0 (нет решений)
    /// </summary>
    static void TestInfeasible()
    {
        Console.WriteLine("=== Тест 2: Несовместная задача ===");
        var problem = new ProblemData
        {
            N = 1, M = 1,
            C = [1],
            A = new int[,] { { 1 } },
            B = [0],
            DMinus = [1],
            DPlus = [6]
        };

        var logger = new Logger();
        var solver = new BranchAndBoundSolver(logger);
        var (solution, _, feasible) = solver.Solve(problem);

        Console.Write(logger);

        if (feasible)
            throw new Exception("Тест 2 провален: задача должна быть несовместна");

        Console.WriteLine("OK: задача несовместна\n");
    }

    /// <summary>
    /// Целочисленный оптимум ЛП: x1+x2->max, x1+x2≤10, 0≤x≤10
    /// Оптимум: [10,0] или [0,10] или [5,5] и т.д., z=10
    /// </summary>
    static void TestIntegerOptimal()
    {
        Console.WriteLine("=== Тест 3: Целочисленный оптимум ===");
        var problem = new ProblemData
        {
            N = 2, M = 1,
            C = [1, 1],
            A = new int[,] { { 1, 1 } },
            B = [10],
            DMinus = [0, 0],
            DPlus = [10, 10]
        };

        var logger = new Logger();
        var solver = new BranchAndBoundSolver(logger);
        var (solution, objValue, feasible) = solver.Solve(problem);

        Console.Write(logger);

        if (!feasible || solution == null)
            throw new Exception("Тест 3 провален: задача несовместна");

        if (objValue != 10)
            throw new Exception($"Тест 3 провален: z={objValue}, ожидалось 10");

        if (solution[0] + solution[1] != 10)
            throw new Exception($"Тест 3 провален: x=[{solution[0]},{solution[1]}], сумма != 10");

        Console.WriteLine($"OK: x=[{solution[0]},{solution[1]}], z={objValue}\n");
    }

    /// <summary>
    /// Дробный оптимум ЛП: 2x1+3x2->max, x1+x2≤5, 0≤x≤5
    /// LP оптимум: x1=0, x2=5, z=15 (целочисленный)
    /// </summary>
    static void TestFractionalOptimal()
    {
        Console.WriteLine("=== Тест 4: Задача с ветвлением ===");
        var problem = new ProblemData
        {
            N = 2, M = 2,
            C = [3, 2],
            A = new int[,] { { 1, 2 }, { 2, 1 } },
            B = [8, 8],
            DMinus = [0, 0],
            DPlus = [5, 5]
        };

        var logger = new Logger();
        var solver = new BranchAndBoundSolver(logger);
        var (solution, objValue, feasible) = solver.Solve(problem);

        Console.Write(logger);

        if (!feasible || solution == null)
            throw new Exception("Тест 4 провален: задача несовместна");

        // Проверяем что план допустим
        if (solution[0] + 2 * solution[1] > 8)
            throw new Exception($"Тест 4 провален: нарушено ограничение 1");
        if (2 * solution[0] + solution[1] > 8)
            throw new Exception($"Тест 4 провален: нарушено ограничение 2");

        int expected = 3 * solution[0] + 2 * solution[1];
        if (objValue != expected)
            throw new Exception($"Тест 4 провален: z={objValue}, но 3*{solution[0]}+2*{solution[1]}={expected}");

        Console.WriteLine($"OK: x=[{solution[0]},{solution[1]}], z={objValue}\n");
    }
}
