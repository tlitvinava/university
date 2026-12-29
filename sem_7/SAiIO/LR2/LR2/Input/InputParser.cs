using System.Text.Json;
using LR2.Models;
using LR2.Utils;

namespace LR2.Input;

public static class InputParser
{
    public static ProblemData Parse(string json)
    {
        using JsonDocument doc = JsonDocument.Parse(json);
        JsonElement root = doc.RootElement;

        int n = root.GetProperty("n").GetInt32();
        int m = root.GetProperty("m").GetInt32();

        if (n <= 0)
            throw new FormatException($"n должно быть положительным, получено {n}");
        if (m <= 0)
            throw new FormatException($"m должно быть положительным, получено {m}");

        int[] c = ParseIntArray(root.GetProperty("c"), "c");
        if (c.Length != n)
            throw new FormatException($"Длина вектора c ({c.Length}) не равна n ({n})");

        int[,] a = ParseMatrix(root.GetProperty("A"), m, n);

        int[] b = ParseIntArray(root.GetProperty("b"), "b");
        if (b.Length != m)
            throw new FormatException($"Длина вектора b ({b.Length}) не равна m ({m})");

        SolveMode mode = ParseMode(root);

        Fraction[]? readyX = null;
        int[]? readyBasis = null;
        if (root.TryGetProperty("lpSolution", out JsonElement lp))
        {
            (readyX, readyBasis) = ParseLpSolution(lp, n);
        }

        return new ProblemData
        {
            N = n,
            M = m,
            C = c,
            A = a,
            B = b,
            Mode = mode,
            ReadySolution = readyX,
            ReadyBasis = readyBasis
        };
    }

    private static SolveMode ParseMode(JsonElement root)
    {
        if (!root.TryGetProperty("mode", out JsonElement modeElement))
            return SolveMode.SingleCut;

        string mode = modeElement.GetString() ?? throw new FormatException("Поле mode должно быть строкой");
        return mode.Trim().ToLowerInvariant() switch
        {
            "singlecut" or "one" or "cut" => SolveMode.SingleCut,
            "full" or "gomory" => SolveMode.Full,
            _ => throw new FormatException($"Неизвестный режим \"{mode}\": ожидается singleCut или full")
        };
    }

    private static (Fraction[] X, int[] Basis) ParseLpSolution(JsonElement lp, int n)
    {
        if (lp.ValueKind != JsonValueKind.Object)
            throw new FormatException("Поле lpSolution должно быть объектом");

        if (!lp.TryGetProperty("x", out JsonElement xElement))
            throw new FormatException("В lpSolution отсутствует поле x");
        if (!lp.TryGetProperty("B", out JsonElement bElement))
            throw new FormatException("В lpSolution отсутствует поле B");

        if (xElement.ValueKind != JsonValueKind.Array || xElement.GetArrayLength() != n)
            throw new FormatException(
                $"В lpSolution вектор x должен содержать {n} компонент, получено {xElement.GetArrayLength()}");

        var x = Matrix.ZeroVector(n);
        int index = 0;
        foreach (JsonElement item in xElement.EnumerateArray())
            x[index++] = ParseFraction(item, "lpSolution.x");

        if (bElement.ValueKind != JsonValueKind.Array)
            throw new FormatException("В lpSolution поле B должно быть массивом");

        var basisList = new List<int>();
        foreach (JsonElement item in bElement.EnumerateArray())
        {
            Fraction value = ParseFraction(item, "lpSolution.B");
            if (!value.IsInteger)
                throw new FormatException($"Индекс базиса должен быть целым числом, получено {value}");

            int oneBased = (int)value.ToBigInteger();
            if (oneBased < 1 || oneBased > n)
                throw new FormatException($"Индекс базиса {oneBased} вне диапазона 1..{n}");
            if (basisList.Contains(oneBased - 1))
                throw new FormatException($"Индекс базиса {oneBased} повторяется");
            basisList.Add(oneBased - 1);
        }

        if (basisList.Count == 0)
            throw new FormatException("Набор базисных индексов B не может быть пустым");

        return (x, basisList.ToArray());
    }

    private static int[] ParseIntArray(JsonElement element, string name)
    {
        if (element.ValueKind != JsonValueKind.Array)
            throw new FormatException($"Поле {name} должно быть массивом");

        var result = new int[element.GetArrayLength()];
        int i = 0;
        foreach (JsonElement item in element.EnumerateArray())
        {
            if (item.ValueKind != JsonValueKind.Number || !item.TryGetInt32(out result[i]))
                throw new FormatException($"Элемент {i} поля {name} должен быть целым числом");
            i++;
        }

        return result;
    }

    private static int[,] ParseMatrix(JsonElement element, int rows, int cols)
    {
        if (element.ValueKind != JsonValueKind.Array)
            throw new FormatException("Поле A должно быть массивом");

        var matrix = new int[rows, cols];
        int r = 0;
        foreach (JsonElement rowElement in element.EnumerateArray())
        {
            if (r >= rows)
                throw new FormatException($"Матрица A имеет больше {rows} строк");

            if (rowElement.ValueKind != JsonValueKind.Array)
                throw new FormatException($"Строка {r} матрицы A должна быть массивом");

            int c = 0;
            foreach (JsonElement item in rowElement.EnumerateArray())
            {
                if (!item.TryGetInt32(out matrix[r, c]))
                    throw new FormatException($"Элемент ({r}, {c}) матрицы A должен быть целым числом");
                c++;
                if (c > cols)
                    throw new FormatException($"Строка {r} матрицы A имеет больше {cols} столбцов");
            }

            if (c != cols)
                throw new FormatException($"Строка {r} матрицы A имеет {c} столбцов, ожидалось {cols}");
            r++;
        }

        if (r != rows)
            throw new FormatException($"Матрица A имеет {r} строк, ожидалось {rows}");

        return matrix;
    }

    private static Fraction ParseFraction(JsonElement element, string name)
    {
        switch (element.ValueKind)
        {
            case JsonValueKind.Number:
                return Fraction.Parse(element.GetRawText());
            case JsonValueKind.String:
                string text = element.GetString() ?? string.Empty;
                try
                {
                    return Fraction.Parse(text);
                }
                catch (Exception ex) when (ex is FormatException or ArgumentException)
                {
                    throw new FormatException($"Некорректное значение \"{text}\" в поле {name}: {ex.Message}");
                }
            default:
                throw new FormatException($"Элемент поля {name} должен быть числом или строкой");
        }
    }
}
