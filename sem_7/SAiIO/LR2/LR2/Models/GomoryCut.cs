using LR2.Utils;

namespace LR2.Models;

public sealed class GomoryCut
{
    public int VariableIndex { get; set; }

    public int PositionInBasis { get; set; }

    public Fraction VariableValue { get; set; }

    public Fraction RightHandSide { get; set; }

    public Fraction[] Coefficients { get; set; } = [];

    public int[] Basis { get; set; } = [];

    public int[] NonBasic { get; set; } = [];

    public Fraction[,] BasisInverse { get; set; } = Matrix.Zero(0, 0);

    public Fraction[,] Transformed { get; set; } = Matrix.Zero(0, 0);

    public Fraction[] Row { get; set; } = [];

    public Fraction[] RowFractionalParts { get; set; } = [];

    public int SlackIndex { get; set; } = -1;

    public string EquationText(int originalCount) =>
        Logger.EquationText(originalCount, Coefficients, SlackNumber(originalCount));

    public int SlackNumber(int originalCount) =>
        Coefficients.Length > 0 ? Math.Max(0, Coefficients.Length - originalCount) : 0;
}
