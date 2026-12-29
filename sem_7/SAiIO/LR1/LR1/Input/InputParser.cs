using System.Text.Json;
using LR1.Models;

namespace LR1.Input;

public static class InputParser
{
    public static ProblemData Parse(string json)
    {
        using var doc = JsonDocument.Parse(json);
        var root = doc.RootElement;

        int n = root.GetProperty("n").GetInt32();
        int m = root.GetProperty("m").GetInt32();

        int[] c = ParseArray(root.GetProperty("c"));
        if (c.Length != n)
            throw new FormatException($"Длина вектора c ({c.Length}) не равна n ({n})");

        int[,] a = ParseMatrix(root.GetProperty("A"), m, n);
        int[] b = ParseArray(root.GetProperty("b"));
        if (b.Length != m)
            throw new FormatException($"Длина вектора b ({b.Length}) не равна m ({m})");

        int[] dMinus = ParseArray(root.GetProperty("dMinus"));
        if (dMinus.Length != n)
            throw new FormatException($"Длина вектора d- ({dMinus.Length}) не равна n ({n})");

        int[] dPlus = ParseArray(root.GetProperty("dPlus"));
        if (dPlus.Length != n)
            throw new FormatException($"Длина вектора d+ ({dPlus.Length}) не равна n ({n})");

        return new ProblemData
        {
            N = n,
            M = m,
            C = c,
            A = a,
            B = b,
            DMinus = dMinus,
            DPlus = dPlus
        };
    }

    private static int[] ParseArray(JsonElement element)
    {
        int[] arr = new int[element.GetArrayLength()];
        int i = 0;
        foreach (var item in element.EnumerateArray())
            arr[i++] = item.GetInt32();
        return arr;
    }

    private static int[,] ParseMatrix(JsonElement element, int rows, int cols)
    {
        int[,] matrix = new int[rows, cols];
        int r = 0;
        foreach (var row in element.EnumerateArray())
        {
            int c = 0;
            foreach (var val in row.EnumerateArray())
                matrix[r, c++] = val.GetInt32();
            if (c != cols)
                throw new FormatException($"Строка {r} матрицы A имеет {c} столбцов, ожидалось {cols}");
            r++;
        }
        if (r != rows)
            throw new FormatException($"Матрица A имеет {r} строк, ожидалось {rows}");
        return matrix;
    }
}
