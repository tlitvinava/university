using System.Text;

namespace LR2.Utils;

public static class F
{
    public static string Num(Fraction value) => value.IsInteger ? value.Num.ToString() : $"{value.Num}/{value.Den}";

    public static string Vec(IEnumerable<Fraction> v) => "[" + string.Join(", ", v.Select(Num)) + "]";

    public static string Vec(IEnumerable<int> v) => "[" + string.Join(", ", v) + "]";

    public static string Mat(Fraction[,] a)
    {
        int rows = a.GetLength(0);
        int cols = a.GetLength(1);
        var sb = new StringBuilder("[");
        for (int i = 0; i < rows; i++)
        {
            if (i > 0)
                sb.Append("; ");
            for (int j = 0; j < cols; j++)
            {
                if (j > 0)
                    sb.Append(", ");
                sb.Append(Num(a[i, j]));
            }
        }
        return sb.Append(']').ToString();
    }

    public static string Mat(int[,] a)
    {
        int rows = a.GetLength(0);
        int cols = a.GetLength(1);
        var sb = new StringBuilder("[");
        for (int i = 0; i < rows; i++)
        {
            if (i > 0)
                sb.Append("; ");
            for (int j = 0; j < cols; j++)
            {
                if (j > 0)
                    sb.Append(", ");
                sb.Append(a[i, j]);
            }
        }
        return sb.Append(']').ToString();
    }
}
