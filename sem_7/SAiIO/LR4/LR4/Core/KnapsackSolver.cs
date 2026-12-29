using LR4.Models;

namespace LR4.Core;

public static class KnapsackSolver
{
    private const long MaxTableCells = 50_000_000;

    // ================ Шаг 1: прямой ход — таблица OPT ================
    // Таблица OPT размером (n+1) × (B+1).
    // общий случай k ≥ 2:
    //   OPT(k, b) = max(OPT(k-1, b), OPT(k-1, b - v_k) + c_k),  если v_k ≤ b;
    //   OPT(k, b) = OPT(k-1, b),                                  если v_k > b.
    public static int[,] FillOpt(int[] v, int[] c, int B)
    {
        int n = v.Length;
        CheckTableSize(n, B);

        var opt = new int[n + 1, B + 1];

        // ------ Шаг 1.1: базовый случай k = 0 ------
        // Строка k = 0: OPT(0, b) = 0 для всех b (пустое множество предметов).
        for (int b = 0; b <= B; b++)
            opt[0, b] = 0;

        // ------ Шаг 1.2: заполнение строк k = 1..n по формуле (2) ------
        // Строки считаются сверху вниз: строка k использует только уже готовую строку k-1.
        for (int k = 1; k <= n; k++)
        {
            int vk = v[k - 1]; // объём предмета k
            int ck = c[k - 1]; // ценность предмета k

            // Строка k: перебор ёмкости b = 0..B.
            for (int b = 0; b <= B; b++)
            {
                if (vk <= b)
                {
                    // Формула (2), первая ветвь (v_k ≤ b): выбор между пропуском k-го
                    // предмета (without) и его взятием (with).
                    int without = opt[k - 1, b];
                    int with = opt[k - 1, b - vk] + ck;
                    opt[k, b] = Math.Max(without, with);
                }
                else
                {
                    // Формула (2), вторая ветвь (v_k > b): предмет не помещается,
                    // ответ совпадает с задачей (k-1, b).
                    opt[k, b] = opt[k - 1, b];
                }
            }
        }

        return opt;
    }

    // ================ Шаг 2: прямой ход — таблица признаков x ================
    // Заполнение таблицы признаков x(k, b) по формуле (3) ТЗ:
    //   x(k, b) = 1, если v_k ≤ b и OPT(k-1, b - v_k) + c_k > OPT(k-1, b);
    //   x(k, b) = 0, иначе (в том числе при равенстве — предпочтение пропуску).
    public static bool[,] FillX(int[] v, int[] c, int B, int[,] opt)
    {
        int n = v.Length;
        var x = new bool[n + 1, B + 1];

        // ------ Шаг 2.1: перебор предметов k = 1..n и ёмкостей b = 0..B ------
        for (int k = 1; k <= n; k++)
        {
            int vk = v[k - 1];
            int ck = c[k - 1];

            for (int b = 0; b <= B; b++)
            {
                // Формула (3): предмет k берётся, только если взятие строго улучшает ответ.
                x[k, b] = vk <= b && opt[k - 1, b - vk] + ck > opt[k - 1, b];
            }
        }

        return x;
    }

    // ================ Шаг 3: обратный ход — восстановление набора ================
    // Обратный ход (п. 2.4, п. 7 ТЗ): восстановление набора предметов по таблице x.
    //   remaining = B;
    //   for i = n .. 1:
    //       если x(i, remaining) = 1: взять предмет i, remaining -= v_i.
    // Выполняется после Шага 2: используется таблица x, заполненная по формуле (3).
    // Возвращает номера предметов (1-based) по возрастанию.
    public static List<int> Restore(int[] v, int B, bool[,] x)
    {
        int n = v.Length;
        var chosen = new List<int>();
        int remaining = B; // остаточная ёмкость рюкзака на текущем шаге

        // ------ Шаг 3.1: проход по предметам с n до 1 ------
        for (int i = n; i >= 1; i--)
        {
            // Формула (4): x(i, remaining) — признак выбора i-го предмета
            // в задаче с ёмкостью remaining (предметы i+1..n уже обработаны).
            if (x[i, remaining])
            {
                chosen.Add(i);
                remaining -= v[i - 1]; // уменьшаем ёмкость на объём взятого предмета
            }
        }

        chosen.Reverse(); // к порядку 1..n для наглядности вывода
        return chosen;
    }

    public static Solution Solve(ProblemData problem)
    {
        int[] v = problem.V;
        int[] c = problem.C;
        int B = problem.B;
        int n = problem.N;

        // Шаг 1 (прямой ход): таблица OPT(k, b) по формулам (1)–(2).
        int[,] opt = FillOpt(v, c, B);

        // Шаг 2 (прямой ход): таблица признаков x(k, b) по формуле (3);
        bool[,] x = FillX(v, c, B, opt);

        // Шаг 3 (обратный ход): набор предметов x_1..x_n по формуле (4);
        List<int> chosen = Restore(v, B, x);

        // ------ Шаг 4: подсчёт сводки и проверка инвариантов ------
        // Суммарные объём и ценность выбранного набора — для проверки результата.
        int totalVolume = 0;
        int totalValue = 0;
        foreach (int i in chosen)
        {
            totalVolume += v[i - 1];
            totalValue += c[i - 1];
        }

        // Проверка корректности решения: объём ≤ B, предметы уникальны,
        // ценность набора совпадает с OPT(n, B).
        if (totalVolume > B)
            throw new InvalidOperationException(
                $"Суммарный объём выбранных предметов {totalVolume} превышает вместимость B = {B}.");
        if (chosen.Distinct().Count() != chosen.Count)
            throw new InvalidOperationException("Предметы в решении повторяются.");
        if (totalValue != opt[n, B])
            throw new InvalidOperationException(
                $"Суммарная ценность набора {totalValue} не совпадает с OPT({n}, {B}) = {opt[n, B]}.");

        // Ответ: OPT(n, B) — п. 2.4.1 ТЗ; chosen — п. 2.4.3 ТЗ.
        return new Solution(opt[n, B], chosen, totalVolume, totalValue, opt, x);
    }

    // Проверка, что таблица (n+1)×(B+1) помещается в память.
    private static void CheckTableSize(int n, int B)
    {
        long cells = (long)(n + 1) * (B + 1);
        if (cells > MaxTableCells)
            throw new InvalidOperationException(
                $"Слишком большой объём задачи: таблица ДП содержит {cells} ячеек (допустимо не более {MaxTableCells}). " +
                "Уменьшите B (память O(n·B)).");
    }
}
