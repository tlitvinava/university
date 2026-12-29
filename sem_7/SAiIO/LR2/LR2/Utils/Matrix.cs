using System.Numerics;

namespace LR2.Utils;

public static class Matrix
{
    public static Fraction[] ZeroVector(int n)
    {
        var v = new Fraction[n];
        Array.Fill(v, Fraction.Zero);
        return v;
    }

    public static Fraction[,] Zero(int rows, int cols)
    {
        var a = new Fraction[rows, cols];
        for (int i = 0; i < rows; i++)
            for (int j = 0; j < cols; j++)
                a[i, j] = Fraction.Zero;
        return a;
    }

    public static Fraction[,] Identity(int size)
    {
        var a = Zero(size, size);
        for (int i = 0; i < size; i++)
            a[i, i] = Fraction.One;
        return a;
    }

    public static Fraction[,] FromInts(int[,] a)
    {
        int rows = a.GetLength(0);
        int cols = a.GetLength(1);
        var result = Zero(rows, cols);
        for (int i = 0; i < rows; i++)
            for (int j = 0; j < cols; j++)
                result[i, j] = new Fraction(new BigInteger(a[i, j]));
        return result;
    }

    public static Fraction[] FromInts(int[] v)
    {
        var result = ZeroVector(v.Length);
        for (int i = 0; i < v.Length; i++)
            result[i] = new Fraction(new BigInteger(v[i]));
        return result;
    }

    public static Fraction[,] Transpose(Fraction[,] a)
    {
        int rows = a.GetLength(0);
        int cols = a.GetLength(1);
        var t = Zero(cols, rows);
        for (int i = 0; i < rows; i++)
            for (int j = 0; j < cols; j++)
                t[j, i] = a[i, j];
        return t;
    }

    public static Fraction[,] Multiply(Fraction[,] a, Fraction[,] b)
    {
        int rows = a.GetLength(0);
        int inner = a.GetLength(1);
        int cols = b.GetLength(1);
        if (b.GetLength(0) != inner)
            throw new ArgumentException($"Несовместимые размеры матриц: {a.GetLength(0)}x{inner} и {b.GetLength(0)}x{b.GetLength(1)}");

        var c = Zero(rows, cols);
        for (int i = 0; i < rows; i++)
            for (int k = 0; k < inner; k++)
            {
                if (a[i, k].IsZero)
                    continue;
                for (int j = 0; j < cols; j++)
                    c[i, j] += a[i, k] * b[k, j];
            }
        return c;
    }

    public static Fraction[] Multiply(Fraction[,] a, Fraction[] v)
    {
        int rows = a.GetLength(0);
        int cols = a.GetLength(1);
        if (v.Length != cols)
            throw new ArgumentException($"Несовместимые размеры: матрица {rows}x{cols}, вектор {v.Length}");

        var result = ZeroVector(rows);
        for (int i = 0; i < rows; i++)
            for (int j = 0; j < cols; j++)
                result[i] += a[i, j] * v[j];
        return result;
    }

    public static Fraction Dot(Fraction[] a, Fraction[] b)
    {
        if (a.Length != b.Length)
            throw new ArgumentException($"Несовместимые размеры векторов: {a.Length} и {b.Length}");

        Fraction sum = Fraction.Zero;
        for (int i = 0; i < a.Length; i++)
            sum += a[i] * b[i];
        return sum;
    }

    public static Fraction[,] SelectColumns(Fraction[,] a, int[] columns)
    {
        int rows = a.GetLength(0);
        var result = Zero(rows, columns.Length);
        for (int i = 0; i < rows; i++)
            for (int j = 0; j < columns.Length; j++)
                result[i, j] = a[i, columns[j]];
        return result;
    }

    public static Fraction[,] SelectRows(Fraction[,] a, int[] rows)
    {
        int cols = a.GetLength(1);
        var result = Zero(rows.Length, cols);
        for (int i = 0; i < rows.Length; i++)
            for (int j = 0; j < cols; j++)
                result[i, j] = a[rows[i], j];
        return result;
    }

    public static Fraction[] Row(Fraction[,] a, int row)
    {
        int cols = a.GetLength(1);
        var result = ZeroVector(cols);
        for (int j = 0; j < cols; j++)
            result[j] = a[row, j];
        return result;
    }

    public static Fraction[,] Inverse(Fraction[,] a)
    {
        int size = a.GetLength(0);
        if (a.GetLength(1) != size)
            throw new ArgumentException($"Обращать можно только квадратную матрицу, получена {a.GetLength(0)}x{a.GetLength(1)}");

        int width = 2 * size;
        var t = Zero(size, width);
        for (int i = 0; i < size; i++)
        {
            for (int j = 0; j < size; j++)
                t[i, j] = a[i, j];
            t[i, size + i] = Fraction.One;
        }

        for (int col = 0; col < size; col++)
        {
            int pivotRow = -1;
            for (int i = col; i < size; i++)
            {
                if (!t[i, col].IsZero)
                {
                    pivotRow = i;
                    break;
                }
            }

            if (pivotRow < 0)
                throw new InvalidOperationException(
                    $"Матрица A_B вырождена (столбец {col + 1} не имеет ведущего элемента), обратной матрицы не существует");

            if (pivotRow != col)
            {
                for (int j = 0; j < width; j++)
                    (t[col, j], t[pivotRow, j]) = (t[pivotRow, j], t[col, j]);
            }

            Fraction pivot = t[col, col];
            for (int j = 0; j < width; j++)
                t[col, j] /= pivot;

            for (int i = 0; i < size; i++)
            {
                if (i == col || t[i, col].IsZero)
                    continue;
                Fraction factor = t[i, col];
                for (int j = 0; j < width; j++)
                    t[i, j] -= factor * t[col, j];
            }
        }

        var result = Zero(size, size);
        for (int i = 0; i < size; i++)
            for (int j = 0; j < size; j++)
                result[i, j] = t[i, size + j];
        return result;
    }

    public static bool AreEqual(Fraction[,] a, Fraction[,] b)
    {
        if (a.GetLength(0) != b.GetLength(0) || a.GetLength(1) != b.GetLength(1))
            return false;
        for (int i = 0; i < a.GetLength(0); i++)
            for (int j = 0; j < a.GetLength(1); j++)
                if (a[i, j] != b[i, j])
                    return false;
        return true;
    }
}
