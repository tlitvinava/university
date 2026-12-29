namespace LR4.Models;

// Решение задачи о рюкзаке: OPT(n, B), восстановленный набор предметов и таблицы ДП.
public sealed class Solution
{
    // Максимальная суммарная ценность OPT(n, B) — ответ по п. 2.4.1 ТЗ.
    public int MaxValue { get; }

    // Номера выбранных предметов (1-based), по возрастанию; пусто, если ничего не выбрано.
    public IReadOnlyList<int> Chosen { get; }

    // Суммарный объём выбранных предметов (для проверки Σ v_i ≤ B).
    public int TotalVolume { get; }

    // Суммарная ценность выбранных предметов (для проверки совпадения с MaxValue).
    public int TotalValue { get; }

    // Таблица OPT(k, b), размер (n+1)×(B+1) — прямой ход ДП.
    public int[,] Opt { get; }

    // Таблица x(k, b), размер (n+1)×(B+1) — признаки выбора предметов (строка 0 не используется).
    public bool[,] X { get; }

    public Solution(int maxValue, IReadOnlyList<int> chosen, int totalVolume, int totalValue, int[,] opt, bool[,] x)
    {
        MaxValue = maxValue;
        Chosen = chosen;
        TotalVolume = totalVolume;
        TotalValue = totalValue;
        Opt = opt;
        X = x;
    }
}
