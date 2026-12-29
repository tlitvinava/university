using LR1.Core;
using LR1.Input;
using LR1.Utils;
using LR1.Tests;

if (args.Length > 0 && args[0] == "--test")
{
    SolverTests.RunAll();
    return 0;
}

string filePath = args.Length > 0 ? args[0] : "input.json";

if (!File.Exists(filePath))
{
    Console.Error.WriteLine($"Файл не найден: {filePath}");
    return 1;
}

string json = File.ReadAllText(filePath);
var problem = InputParser.Parse(json);

Console.WriteLine("Входные данные:");
Console.WriteLine($"  n = {problem.N}, m = {problem.M}");
Console.WriteLine($"  c = [{string.Join(", ", problem.C)}]");
Console.WriteLine($"  b = [{string.Join(", ", problem.B)}]");
Console.WriteLine($"  d- = [{string.Join(", ", problem.DMinus)}]");
Console.WriteLine($"  d+ = [{string.Join(", ", problem.DPlus)}]");
Console.WriteLine("  A:");
for (int i = 0; i < problem.M; i++)
{
    int[] row = new int[problem.N];
    for (int j = 0; j < problem.N; j++)
        row[j] = problem.A[i, j];
    Console.WriteLine($"    [{string.Join(", ", row)}]");
}
Console.WriteLine();

var logger = new Logger();
var solver = new BranchAndBoundSolver(logger);
var (solution, objectiveValue, feasible) = solver.Solve(problem);

Console.WriteLine("--- Лог операций ---");
Console.Write(logger);

return 0;
