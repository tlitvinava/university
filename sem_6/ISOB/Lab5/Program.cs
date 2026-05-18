bool isProtected = true;

static void EncryptString(int key, char[] buffer, string? input)
{
	for (int i = 0; i < input?.Length; i++)
	{
		buffer[i] = (char)((char.ToLower(input[i]) + key) % 26 + 'a');
	}
}

const int bufferSize = 10;
const int key = 5;
var buffer = new char[bufferSize];

Console.Write($"Program mode: ");
Console.ForegroundColor = isProtected ? ConsoleColor.Green : ConsoleColor.Yellow;
Console.WriteLine(isProtected ? "Protected." : "Unprotected!");
Console.ForegroundColor = ConsoleColor.Gray;
Console.WriteLine($"Enter string (buffer size: {bufferSize}):");

var input = Console.ReadLine();

if (isProtected)
{
	if (input?.Length > bufferSize)
	{
		Console.WriteLine("Error: buffer overflow prevented.");
	}
	else
	{
		EncryptString(key, buffer, input);

		Console.WriteLine("Data successfully written to buffer and encrypted:");
		Console.WriteLine(new string(buffer, 0, input?.Length ?? 0));
	}
}
else
{
	EncryptString(key, buffer, input);

	Console.WriteLine("Data successfully written to buffer and encrypted:");
	Console.WriteLine(new string(buffer, 0, Math.Min(input?.Length ?? 0, bufferSize)));
}
