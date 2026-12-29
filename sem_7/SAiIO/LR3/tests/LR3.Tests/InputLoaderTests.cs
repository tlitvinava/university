using LR3;

namespace LR3.Tests;

// Тесты загрузки и проверки входных данных (файл, JSON-строка, встроенный пример).
public class InputLoaderTests
{
    [Fact]
    public void LoadFromJson_Valid_ParsesDimensionsAndMatrix()
    {
        var problem = InputLoader.LoadFromJson(
            """
            { "P": 3, "Q": 3,
              "A": [ [0, 1, 2, 3],
                     [0, 0, 1, 2],
                     [0, 2, 2, 3] ] }
            """);

        Assert.Equal(3, problem.P);
        Assert.Equal(3, problem.Q);

        // Матрица индексируется с 1 по строкам: A[1, 3] = 3, A[3, 0] = 0.
        Assert.Equal(3, problem.A[1, 3]);
        Assert.Equal(2, problem.A[3, 1]);
        Assert.Equal(0, problem.A[3, 0]);
    }

    [Fact]
    public void LoadFromFile_Example1_MatchesBuiltInDemo()
    {
        string path = Path.Combine(AppContext.BaseDirectory, "data", "example1.json");

        var fromFile = InputLoader.LoadFromFile(path);
        var demo = InputLoader.CreateDemo();

        Assert.Equal(demo.P, fromFile.P);
        Assert.Equal(demo.Q, fromFile.Q);
        for (int p = 1; p <= demo.P; p++)
            for (int q = 0; q <= demo.Q; q++)
                Assert.Equal(demo.A[p, q], fromFile.A[p, q]);
    }

    [Fact]
    public void LoadFromFile_MissingFile_ThrowsInputDataException()
    {
        var ex = Assert.Throws<InputDataException>(
            () => InputLoader.LoadFromFile(Path.Combine(AppContext.BaseDirectory, "data", "no_such_file.json")));
        Assert.Contains("Не удалось прочитать файл", ex.Message);
    }

    [Fact]
    public void LoadFromJson_Malformed_ThrowsInputDataException()
    {
        Assert.Throws<InputDataException>(() => InputLoader.LoadFromJson("{ not a json"));
        Assert.Throws<InputDataException>(() => InputLoader.LoadFromJson(""));
    }

    [Fact]
    public void LoadFromJson_PZero_ThrowsInputDataException()
    {
        var ex = Assert.Throws<InputDataException>(
            () => InputLoader.LoadFromJson("""{ "P": 0, "Q": 1, "A": [[0, 1]] }"""));
        Assert.Contains("не меньше 1", ex.Message);
    }

    [Fact]
    public void LoadFromJson_NegativeQ_ThrowsInputDataException()
    {
        var ex = Assert.Throws<InputDataException>(
            () => InputLoader.LoadFromJson("""{ "P": 1, "Q": -1, "A": [[0]] }"""));
        Assert.Contains("не должно быть отрицательным", ex.Message);
    }

    [Fact]
    public void LoadFromJson_WrongRowCount_ThrowsInputDataException()
    {
        var ex = Assert.Throws<InputDataException>(
            () => InputLoader.LoadFromJson(
                """
                { "P": 3, "Q": 3,
                  "A": [ [0, 1, 2, 3],
                         [0, 0, 1, 2] ] }
                """));
        Assert.Contains("3 строк", ex.Message);
    }

    [Fact]
    public void LoadFromJson_WrongColumnCount_ThrowsInputDataException()
    {
        var ex = Assert.Throws<InputDataException>(
            () => InputLoader.LoadFromJson(
                """
                { "P": 2, "Q": 3,
                  "A": [ [0, 1, 2, 3],
                         [0, 0, 1] ] }
                """));
        Assert.Contains("Строка 2", ex.Message);
        Assert.Contains("4 элементов", ex.Message);
    }

    [Fact]
    public void LoadFromJson_MissingMatrix_ThrowsInputDataException()
    {
        var ex = Assert.Throws<InputDataException>(
            () => InputLoader.LoadFromJson("""{ "P": 1, "Q": 1 }"""));
        Assert.Contains("Матрица", ex.Message);
    }
}
