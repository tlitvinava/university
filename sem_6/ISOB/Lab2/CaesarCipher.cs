using System.Text;

namespace Lab2;

public static class CaesarCipher
{
	private const int EngAlphabetSize = 26;
	private const int RusAlphabetSize = 32;

	public static string Encrypt(string text, int shift)
	{
		StringBuilder result = new StringBuilder();

		foreach (char c in text)
		{
			if (char.IsLetter(c))
			{
				if (IsRussian(c))
				{
					shift %= RusAlphabetSize;
					char baseChar = char.IsUpper(c) ? 'А' : 'а';
					char encryptedChar = (char)((c - baseChar + shift) % RusAlphabetSize + baseChar);
					result.Append(encryptedChar);
				}
				else
				{
					shift %= EngAlphabetSize;
					char baseChar = char.IsUpper(c) ? 'A' : 'a';
					char encryptedChar = (char)((c - baseChar + shift) % EngAlphabetSize + baseChar);
					result.Append(encryptedChar);
				}
			}
			else
			{
				result.Append(c);
			}
		}

		return result.ToString();
	}

	public static string Decrypt(string text, int shift)
	{
		StringBuilder result = new StringBuilder();

		foreach (char c in text)
		{
			if (char.IsLetter(c))
			{
				if (IsRussian(c))
				{
					shift %= RusAlphabetSize;
					char baseChar = char.IsUpper(c) ? 'А' : 'а';
					char decryptedChar = (char)((c - baseChar - shift + RusAlphabetSize) % RusAlphabetSize + baseChar);
					result.Append(decryptedChar);
				}
				else
				{
					shift %= EngAlphabetSize;
					char baseChar = char.IsUpper(c) ? 'A' : 'a';
					char decryptedChar = (char)((c - baseChar - shift + EngAlphabetSize) % EngAlphabetSize + baseChar);
					result.Append(decryptedChar);
				}
			}
			else
			{
				result.Append(c);
			}
		}

		return result.ToString();
	}

	private static bool IsRussian(char c)
	{
		return c >= 'А' && c <= 'я' || c == 'Ё' || c == 'ё';
	}
}