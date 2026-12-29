using System.Text.Json;
using LR2.Core;
using LR2.Input;
using LR2.Models;
using LR2.Tests;
using LR2.Utils;

// Точка входа: dotnet run --project LR2 -- input.json | dotnet run --project LR2 -- --test


/*c = (5, 4, 0, 0)
A = (2 1 1 0)
    (1 3 0 1)
b = (10, 12)
n = 4
m = 2*/

if (args.Length > 0 && args[0] == "--test")
{
    return GomoryTests.RunAll() ? 0 : 1;
}

string filePath = args.Length > 0 ? args[0] : "input.json";
if (!File.Exists(filePath))
{
    Console.Error.WriteLine($"Файл не найден: {filePath}");
    return 1;
}

ProblemData problem;
try
{
    problem = InputParser.Parse(File.ReadAllText(filePath));
}
catch (Exception ex) when (ex is FormatException or JsonException or InvalidOperationException or KeyNotFoundException)
{
    Console.Error.WriteLine($"Ошибка входных данных: {ex.Message}");
    return 2;
}

Console.WriteLine("Входные данные:");
Console.WriteLine($"  n = {problem.N}, m = {problem.M}");
Console.WriteLine($"  Режим: {(problem.Mode == SolveMode.Full ? "полный метод Гомори (п. 9 ТЗ)" : "одно отсечение (шаги 1-11 ТЗ)")}");
Console.WriteLine($"  c = {F.Vec(problem.C)}");
Console.WriteLine($"  b = {F.Vec(problem.B)}");
Console.WriteLine($"  A = {F.Mat(problem.A)}");
if (problem.ReadySolution is not null && problem.ReadyBasis is not null)
    Console.WriteLine($"  Готовое решение ЛП: x̄ = {F.Vec(problem.ReadySolution)}, B = ({string.Join(", ", problem.ReadyBasis.Select(v => v + 1))})");
Console.WriteLine();

var logger = new Logger();
var solver = new GomorySolver(logger);

SolveResult result;
try
{
    result = problem.Mode == SolveMode.Full
        ? solver.SolveFull(problem)
        : solver.SolveOnce(problem);
}
catch (Exception ex) when (ex is InvalidOperationException or ArgumentException or DivideByZeroException)
{
    Console.Error.WriteLine($"Ошибка построения отсечения: {ex.Message}");
    return 3;
}

Console.WriteLine("--- Лог операций ---");
Console.Write(logger);

Console.WriteLine();
Console.WriteLine("=== РЕЗУЛЬТАТ ===");
switch (result.Outcome)
{
    case SolveOutcome.InfeasibleOrUnbounded:
        Console.WriteLine(SolveResult.InfeasibleOrUnboundedMessage);
        break;

    case SolveOutcome.IterationLimitReached:
        Console.WriteLine($"Достигнут предел итераций метода Гомори. Построено отсечений: {result.Cuts.Count}");
        break;

    case SolveOutcome.IntegerOptimal:
        Console.WriteLine($"Оптимальный целочисленный план: x = {F.Vec(result.Solution!)}");
        Console.WriteLine($"Значение целевой функции: c^T x = {F.Num(result.ObjectiveValue)}");
        if (result.Cuts.Count > 0)
            Console.WriteLine($"Построено отсечений Гомори: {result.Cuts.Count}");
        break;

    case SolveOutcome.CutGenerated:
        PrintCut(result.Cut!, result.OriginalVariableCount);
        break;
}

return 0;

// Вывод отсекающего ограничения Гомори в виде, требуемом п. 4.2 ТЗ.
static void PrintCut(GomoryCut cut, int originalCount)
{
    Console.WriteLine($"Отсекающее ограничение Гомори (дробная компонента x{cut.VariableIndex + 1} = " +
                      $"{F.Num(cut.VariableValue)}, её позиция в базисе k = {cut.PositionInBasis}):");
    Console.WriteLine($"  {cut.EquationText(originalCount)} = {F.Num(cut.RightHandSide)}");
    Console.WriteLine($"  Вектор коэффициентов при переменных ({cut.Coefficients.Length} элементов): {F.Vec(cut.Coefficients)}");
    Console.WriteLine($"  Свободный член: {F.Num(cut.RightHandSide)}");
    Console.WriteLine($"  Базисные индексы (1-based): ({string.Join(", ", cut.Basis.Select(v => v + 1))})");
    Console.WriteLine($"  Небазисные индексы (1-based): ({string.Join(", ", cut.NonBasic.Select(v => v + 1))})");
    Console.WriteLine($"  Строка l: {F.Vec(cut.Row)}, дробные части: {F.Vec(cut.RowFractionalParts)}");
}
