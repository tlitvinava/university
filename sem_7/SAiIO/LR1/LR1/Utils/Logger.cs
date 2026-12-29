using System.Text;
using LR1.Models;

namespace LR1.Utils;

public sealed class Logger
{
    private readonly StringBuilder _sb = new();
    private int _iteration;

    public void Log(string message)
    {
        _sb.AppendLine(message);
    }

    public void LogIterationStart()
    {
        _iteration++;
        _sb.AppendLine($"=== Итерация {_iteration} ===");
    }

    public void LogCanonicalForm(int totalVars, int totalConstraints, double[] shiftedRhs, double alphaPrime)
    {
        _sb.AppendLine($"  Переменных: {totalVars}, ограничений: {totalConstraints}");
        _sb.AppendLine($"  α' = {FormatDouble(alphaPrime)}");
        _sb.AppendLine($"  b' = [{string.Join(", ", shiftedRhs.Select(FormatDouble))}]");
    }

    public void LogLeavingVariable(int row, double value)
    {
        _sb.AppendLine($"  Выходящая переменная: строка {row}, значение = {FormatDouble(value)}");
    }

    public void LogEnteringVariable(int col, double ratio)
    {
        _sb.AppendLine($"  Входящая переменная: столбец {col}, отношение = {FormatDouble(ratio)}");
    }

    public void LogPivot(int row, int col)
    {
        _sb.AppendLine($"  Опорный элемент: ({row}, {col})");
    }

    public void LogOptimalFound(double objectiveValue, double[] solution)
    {
        _sb.AppendLine($"  Оптимальный план найден: z = {FormatDouble(objectiveValue)}");
        _sb.AppendLine($"  x = [{string.Join(", ", solution.Select(FormatDouble))}]");
    }

    public void LogInfeasible()
    {
        _sb.AppendLine("  Задача несовместна (нет допустимого плана)");
    }

    public void LogBranching(int variable, double value)
    {
        _sb.AppendLine($"  Ветвление по x[{variable}] = {FormatDouble(value)}");
        _sb.AppendLine($"    Ветка вниз:  x[{variable}] <= {Math.Floor(value)}");
        _sb.AppendLine($"    Ветка вверх: x[{variable}] >= {Math.Ceiling(value)}");
    }

    public void LogBestUpdate(double[] solution, double objectiveValue)
    {
        _sb.AppendLine($"  Новый лучший план: z = {FormatDouble(objectiveValue)}");
        _sb.AppendLine($"  x* = [{string.Join(", ", solution.Select(FormatDouble))}]");
    }

    public void LogStackState(int count)
    {
        _sb.AppendLine($"  Размер стека: {count}");
    }

    public void LogFinalResult(int[]? solution, int objectiveValue, bool feasible)
    {
        _sb.AppendLine();
        _sb.AppendLine("=== РЕЗУЛЬТАТ ===");
        if (!feasible || solution == null)
        {
            _sb.AppendLine("Задача несовместна");
        }
        else
        {
            _sb.AppendLine($"Оптимальный план: x = [{string.Join(", ", solution)}]");
            _sb.AppendLine($"Значение целевой функции: {objectiveValue}");
        }
    }

    public void LogStackEmpty()
    {
        _sb.AppendLine("  Стек пуст — завершение поиска");
    }

    public override string ToString() => _sb.ToString();

    private static string FormatDouble(double v)
    {
        if (Math.Abs(v - Math.Round(v)) < 1e-9)
            return ((int)Math.Round(v)).ToString();
        return v.ToString("F6");
    }
}
