using System;
using System.Collections.Generic;
using System.IO;
using System.Text.RegularExpressions;

class PythonObfuscator
{
	static void Main(string[] args)
	{
		string filePath = "C:\\Users\\tlitv\\source\\university_labs\\sem_6\\ISOB\\Lab7\\script.py";

		string code = File.ReadAllText(filePath);
		Dictionary<string, string> obfuscationMap = [];

		string pattern = @"(?<!['""])(\b[_a-zA-Z][_a-zA-Z0-9]*\b)(?!['""])";

		MatchCollection matches = Regex.Matches(code, pattern);
		Random random = new Random();

		foreach (Match match in matches)
		{
			string identifier = match.Value;

			if (IsPythonKeyword(identifier) || IsBuiltinFunction(identifier))
				continue;

			if (!obfuscationMap.ContainsKey(identifier))
			{
				obfuscationMap[identifier] = GenerateRandomString(random, 10);
			}
		}

		foreach (var pair in obfuscationMap)
		{
			code = Regex.Replace(code, $@"\b{pair.Key}\b", pair.Value);
		}

		var obfuscatedFilePath = Path.Combine(
			Path.GetDirectoryName(filePath)!,
			"obfuscated_" + Path.GetFileName(filePath)
		);

		File.WriteAllText(obfuscatedFilePath, code);

		Console.WriteLine($"Обфусцированный файл сохранен как: {obfuscatedFilePath}");
	}

	static bool IsPythonKeyword(string word)
	{
		string[] keywords =
		[
			"False", "None", "True", "and", "as", "assert", "break", "class", "continue",
			"def", "del", "elif", "else", "except", "finally", "for", "from", "global",
			"if", "import", "in", "is", "lambda", "nonlocal", "not", "or", "pass", "raise",
			"return", "try", "while", "with", "yield", "self"
		];
		return Array.Exists(keywords, kw => kw == word);
	}

	static bool IsBuiltinFunction(string word)
	{
		string[] builtins =
		[
			"abs", "all", "any", "bin", "bool", "bytearray", "bytes", "callable", "chr",
			"classmethod", "compile", "complex", "delattr", "dict", "dir", "divmod",
			"enumerate", "eval", "exec", "filter", "float", "format", "frozenset",
			"getattr", "globals", "hasattr", "hash", "help", "hex", "id", "input", "int",
			"isinstance", "issubclass", "iter", "len", "list", "locals", "map", "max",
			"memoryview", "min", "next", "object", "oct", "open", "ord", "pow", "print",
			"property", "range", "repr", "reversed", "round", "set", "setattr", "slice",
			"sorted", "staticmethod", "str", "sum", "super", "tuple", "type", "vars",
			"zip", "__import__", "__init__"
		];
		return Array.Exists(builtins, func => func == word);
	}

	static string GenerateRandomString(Random random, int length)
	{
		const string chars = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ";
		char[] result = new char[length];
		for (int i = 0; i < length; i++)
		{
			result[i] = chars[random.Next(chars.Length)];
		}
		return new string(result);
	}
}
