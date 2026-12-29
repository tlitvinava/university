using System.Numerics;

namespace LR2.Utils;

public readonly struct Fraction : IEquatable<Fraction>, IComparable<Fraction>
{
    public BigInteger Num { get; }

    public BigInteger Den { get; }

    public static readonly Fraction Zero = new(BigInteger.Zero);
    public static readonly Fraction One = new(BigInteger.One);
    public static readonly Fraction MinusOne = new(-BigInteger.One);

    public Fraction(BigInteger value)
    {
        Num = value;
        Den = BigInteger.One;
    }

    public Fraction(BigInteger num, BigInteger den)
    {
        if (den.IsZero)
            throw new DivideByZeroException("Знаменатель дроби не может быть нулём");

        if (den.Sign < 0)
        {
            num = -num;
            den = -den;
        }

        BigInteger g = BigInteger.GreatestCommonDivisor(BigInteger.Abs(num), den);
        Num = num / g;
        Den = den / g;
    }

    public bool IsInteger => Den.IsOne || Num.IsZero;

    public bool IsZero => Num.IsZero;

    public bool IsNegative => Num.Sign < 0;

    public int Sign => Num.Sign;

    public double ToDouble() => (double)Num / (double)Den;

    public BigInteger ToBigInteger()
    {
        if (!IsInteger)
            throw new InvalidOperationException($"Дробь {this} не является целым числом");
        return Num;
    }

    public BigInteger Floor
    {
        get
        {
            // BigInteger.Divide отбрасывает остаток к нулю, а нам нужно вниз
            BigInteger q = BigInteger.Divide(Num, Den);
            if (Num.Sign < 0 && q * Den != Num)
                q -= BigInteger.One;
            return q;
        }
    }

    public BigInteger Ceil => IsInteger ? Floor : Floor + BigInteger.One;

    public Fraction FracPart => this - new Fraction(Floor);

    public Fraction Abs => IsNegative ? -this : this;

    public override string ToString() => IsInteger ? Num.ToString() : $"{Num}/{Den}";

    public static Fraction operator +(Fraction a, Fraction b)
    {
        BigInteger g = BigInteger.GreatestCommonDivisor(a.Den, b.Den);
        BigInteger den = a.Den / g * b.Den;
        return new Fraction(a.Num * (den / a.Den) + b.Num * (den / b.Den), den);
    }

    public static Fraction operator -(Fraction a, Fraction b) => a + (-b);

    public static Fraction operator *(Fraction a, Fraction b)
    {
        // Сокращаем числитель и знаменатель до умножения, чтобы дроби не разрастались
        BigInteger g1 = BigInteger.GreatestCommonDivisor(BigInteger.Abs(a.Num), b.Den);
        BigInteger g2 = BigInteger.GreatestCommonDivisor(BigInteger.Abs(b.Num), a.Den);
        return new Fraction((a.Num / g1) * (b.Num / g2), (a.Den / g2) * (b.Den / g1));
    }

    public static Fraction operator /(Fraction a, Fraction b)
    {
        if (b.Num.IsZero)
            throw new DivideByZeroException("Деление на нулевую дробь");
        return new Fraction(a.Num * b.Den, a.Den * b.Num);
    }

    public static Fraction operator -(Fraction a) => new(-a.Num, a.Den);

    public static Fraction operator +(Fraction a) => a;

    public static bool operator ==(Fraction a, Fraction b) => a.Num == b.Num && a.Den == b.Den;

    public static bool operator !=(Fraction a, Fraction b) => !(a == b);

    public static bool operator <(Fraction a, Fraction b) => a.Num * b.Den < b.Num * a.Den;

    public static bool operator >(Fraction a, Fraction b) => b < a;

    public static bool operator <=(Fraction a, Fraction b) => !(b < a);

    public static bool operator >=(Fraction a, Fraction b) => !(a < b);

    public static implicit operator Fraction(BigInteger value) => new(value);

    public static implicit operator Fraction(int value) => new(new BigInteger(value));

    public static implicit operator Fraction(long value) => new(new BigInteger(value));

    public bool Equals(Fraction other) => this == other;

    public override bool Equals(object? obj) => obj is Fraction other && Equals(other);

    public override int GetHashCode() => HashCode.Combine(Num, Den);

    public int CompareTo(Fraction other)
    {
        BigInteger left = Num * other.Den;
        BigInteger right = other.Num * Den;
        return left.CompareTo(right);
    }

    public static Fraction Parse(string? text)
    {
        if (text is null)
            throw new FormatException("Ожидалась числовая строка, получено null");

        string s = text.Trim();
        if (s.Length == 0)
            throw new FormatException("Пустая строка не является рациональным числом");

        if (s.Contains('/'))
        {
            string[] parts = s.Split('/');
            if (parts.Length != 2)
                throw new FormatException($"Некорректная дробь: \"{text}\"");
            return new Fraction(ParseInteger(parts[0], text), ParseInteger(parts[1], text));
        }

        int exponentPos = s.IndexOfAny(new[] { 'e', 'E' });
        string mantissa = s;
        int exponent = 0;
        if (exponentPos >= 0)
        {
            mantissa = s[..exponentPos];
            exponent = int.Parse(s[(exponentPos + 1)..]);
        }

        int dotPos = mantissa.IndexOf('.');
        Fraction value;
        if (dotPos < 0)
        {
            value = new Fraction(ParseInteger(mantissa, text));
        }
        else
        {
            string intPart = mantissa[..dotPos];
            string fracPart = mantissa[(dotPos + 1)..];
            if (intPart.Length == 0 || intPart == "+" || intPart == "-")
                intPart += "0";
            BigInteger ip = ParseInteger(intPart, text);
            BigInteger fp = fracPart.Length == 0 ? BigInteger.Zero : ParseInteger(fracPart, text);
            BigInteger den = BigInteger.Pow(10, fracPart.Length);
            value = new Fraction(ip * den + fp, den);
        }

        if (exponent > 0)
            value *= new Fraction(BigInteger.Pow(10, exponent));
        else if (exponent < 0)
            value /= new Fraction(BigInteger.Pow(10, -exponent));

        return value;
    }

    private static BigInteger ParseInteger(string part, string original)
    {
        string s = part.Trim();
        if (s.Length == 0)
            throw new FormatException($"Некорректное число: \"{original}\"");
        return BigInteger.Parse(s);
    }
}
