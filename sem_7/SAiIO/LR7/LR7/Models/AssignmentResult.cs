namespace LR7;

// Результат решения задачи о назначениях.
public sealed class AssignmentResult
{
    // Оптимальные позиции (строка, столбец), отсортированные по строке.
    public IReadOnlyList<(int Row, int Col)> Assignment { get; }

    // Минимальная суммарная стоимость.
    public double TotalCost { get; }

    // Лог всех итераций алгоритма.
    public IReadOnlyList<IterationLog> Iterations { get; }

    public AssignmentResult(
        IReadOnlyList<(int Row, int Col)> assignment,
        double totalCost,
        IReadOnlyList<IterationLog> iterations)
    {
        Assignment = assignment;
        TotalCost = totalCost;
        Iterations = iterations;
    }
}
