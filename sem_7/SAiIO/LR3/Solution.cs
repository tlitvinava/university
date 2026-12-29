namespace LR3;

// Результат решения: максимальная прибыль, оптимальное распределение и матрицы B, C.
public sealed class Solution
{
    public int MaxProfit { get; }      // максимальная прибыль B(P, Q)
    public int[] Allocation { get; }   // x[p] — ресурс агента p (1..P), индекс 0 не используется
    public int[,] B { get; }           // матрица Беллмана B
    public int[,] C { get; }           // матрица распределения C

    public Solution(int maxProfit, int[] allocation, int[,] b, int[,] c)
    {
        MaxProfit = maxProfit;
        Allocation = allocation;
        B = b;
        C = c;
    }
}
