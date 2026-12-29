namespace LR3;

// Входные данные задачи: P, Q и матрица прибыли A (строка 0 не используется, индексация с 1).
public sealed class ProblemData
{
    public int P { get; }   // количество агентов P ≥ 1
    public int Q { get; }   // количество единиц ресурса Q ≥ 0
    public int[,] A { get; } // прибыль A[p, q]: агент p (1..P), ресурс q (0..Q)

    // Проверка корректности входных данных: P ≥ 1, Q ≥ 0, размерность A = (P+1)×(Q+1).
    public ProblemData(int p, int q, int[,] a)
    {
        if (p < 1)
            throw new ArgumentException($"Количество агентов P должно быть не меньше 1 (получено {p}).", nameof(p));
        if (q < 0)
            throw new ArgumentException($"Количество ресурса Q не должно быть отрицательным (получено {q}).", nameof(q));
        if (a is null)
            throw new ArgumentNullException(nameof(a));
        if (a.GetLength(0) != p + 1 || a.GetLength(1) != q + 1)
            throw new ArgumentException(
                $"Матрица A должна иметь размерность ({p + 1})×({q + 1}), а имеет {a.GetLength(0)}×{a.GetLength(1)}.",
                nameof(a));

        P = p;
        Q = q;
        A = a;
    }
}
