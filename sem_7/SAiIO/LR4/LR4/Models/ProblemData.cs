namespace LR4.Models;

// Входные данные задачи о целочисленном рюкзаке: n, B и массивы v, c (индексация с 0).
public sealed class ProblemData
{
    public int N { get; }   // количество предметов n ≥ 1
    public int B { get; }   // вместимость рюкзака B ≥ 0
    public int[] V { get; } // объёмы предметов v_i ≥ 0
    public int[] C { get; } // ценности предметов c_i ≥ 0

    // Проверка корректности входных данных (п. 3.1.4 ТЗ):
    // n ≥ 1, B ≥ 0, длины массивов равны n, все v_i и c_i неотрицательны.
    public ProblemData(int n, int b, int[] v, int[] c)
    {
        if (n < 1)
            throw new ArgumentException($"Количество предметов n должно быть не меньше 1 (получено {n}).", nameof(n));
        if (b < 0)
            throw new ArgumentException($"Вместимость рюкзака B не должна быть отрицательной (получено {b}).", nameof(b));
        if (v is null)
            throw new ArgumentNullException(nameof(v));
        if (c is null)
            throw new ArgumentNullException(nameof(c));
        if (v.Length != n)
            throw new ArgumentException(
                $"Массив объёмов v должен содержать n = {n} элементов, а содержит {v.Length}.", nameof(v));
        if (c.Length != n)
            throw new ArgumentException(
                $"Массив ценностей c должен содержать n = {n} элементов, а содержит {c.Length}.", nameof(c));

        for (int i = 0; i < n; i++)
        {
            if (v[i] < 0)
                throw new ArgumentException(
                    $"Объём предмета {i + 1} не может быть отрицательным (получено {v[i]}).", nameof(v));
            if (c[i] < 0)
                throw new ArgumentException(
                    $"Ценность предмета {i + 1} не может быть отрицательной (получено {c[i]}).", nameof(c));
        }

        N = n;
        B = b;
        V = v;
        C = c;
    }
}
