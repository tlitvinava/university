
namespace Lab2;

class Program
{
	const string ThisDirectory = "C:\\Users\\tlitv\\source\\university_labs\\sem_6\\ISOB\\Lab2";
	static void Main()
	{
		string inputFilePath = Path.Combine(ThisDirectory, "original.txt");

		string caesarEncryptedFilePath = Path.Combine(ThisDirectory, "caesar_encrypted.txt");
		string caesarDecryptedFilePath = Path.Combine(ThisDirectory, "caesar_decrypted.txt");
		int caesarShift = 125152;

		ProcessFileUsingCaesarCipher(inputFilePath, caesarEncryptedFilePath, caesarDecryptedFilePath, caesarShift);

		string vigenereEncryptedFilePath = Path.Combine(ThisDirectory, "vigenere_encrypted.txt");
		string vigenereDecryptedFilePath = Path.Combine(ThisDirectory, "vigenere_decrypted.txt");
		string vigenereKey = "КЛЮ123Ч";

		ProcessFileUsingVigenereCipher(inputFilePath, vigenereEncryptedFilePath, vigenereDecryptedFilePath, vigenereKey);
	}

	static void ProcessFileUsingCaesarCipher(string inputFilePath, string encryptedFilePath, string decryptedFilePath, int shift)
	{
		Console.WriteLine("Starting Caesar Cipher");
		Console.WriteLine($"Settings: shift: {shift}");

		string originalText = File.ReadAllText(inputFilePath);
		string encryptedText = CaesarCipher.Encrypt(originalText, shift);
		File.WriteAllText(encryptedFilePath, encryptedText);

		string decryptedText = CaesarCipher.Decrypt(encryptedText, shift);
		File.WriteAllText(decryptedFilePath, decryptedText);

		if (originalText == decryptedText)
		{
			Console.WriteLine("Caesar Cipher: Success! The decrypted text matches the original text.\n");
		}
		else
		{
			Console.WriteLine("Caesar Cipher: Failure! The decrypted text does not match the original text.\n");
		}
	}

	static void ProcessFileUsingVigenereCipher(string inputFilePath, string encryptedFilePath, string decryptedFilePath, string key)
	{
		Console.WriteLine("Starting Vigenere Cipher");
		Console.WriteLine($"Settings: key: {key}");

		key = AdjustVigenereKey(key);

		string originalText = File.ReadAllText(inputFilePath);
		string encryptedText = VigenereCipher.Encrypt(originalText, key);
		File.WriteAllText(encryptedFilePath, encryptedText);

		string decryptedText = VigenereCipher.Decrypt(encryptedText, key);
		File.WriteAllText(decryptedFilePath, decryptedText);

		if (originalText == decryptedText)
		{
			Console.WriteLine("Vigenere Cipher: Success! The decrypted text matches the original text.\n");
		}
		else
		{
			Console.WriteLine("Vigenere Cipher: Failure! The decrypted text does not match the original text.\n");
		}
	}

	private static string AdjustVigenereKey(string key)
	{
		if (key.All(char.IsLetter))
		{
			return key;
		}

		Console.WriteLine($"Warning! Key \'{key}\' contains not only letters. Adjusting to new key.");

		var wrongSymbols = key.Where(x => !char.IsLetter(x)).Select(x => x.ToString());
		foreach (var symbol in wrongSymbols)
		{
			key = key.Replace(symbol, "");
		}

		Console.WriteLine($"New key: {key}");

		return key;
	}
}
