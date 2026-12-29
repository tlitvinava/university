namespace LR5;

// Результат решения задачи о наидлиннейшем (s, t)-пути.
public sealed class Solution
{
    // Достижима ли вершина t из вершины s.
    public bool Reachable { get; }

    // Максимальная длина (s, t)-пути; 0, если пути нет.
    public long MaxLength { get; }

    // Путь в виде последовательности вершин s = v0, v1, …, vk = t.
    public IReadOnlyList<int> Path { get; }

    // Длины дуг пути (по одной на каждую дугу пути).
    public IReadOnlyList<int> EdgeLengths { get; }

    private Solution(bool reachable, long maxLength, IReadOnlyList<int> path, IReadOnlyList<int> edgeLengths)
    {
        Reachable = reachable;
        MaxLength = maxLength;
        Path = path;
        EdgeLengths = edgeLengths;
    }

    // Фабрика: t недостижима из s.
    public static Solution Unreachable() => new(false, 0, Array.Empty<int>(), Array.Empty<int>());

    // Фабрика: путь найден.
    public static Solution Found(long maxLength, List<int> path, List<int> edgeLengths) =>
        new(true, maxLength, path, edgeLengths);
}
