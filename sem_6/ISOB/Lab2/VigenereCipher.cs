using System.Text;

namespace Lab2;

public static class VigenereCipher
{
	private const int EngAlphabetSize = 26;
	private const int RusAlphabetSize = 32;

	public static string Encrypt(string text, string key)
	{
		StringBuilder result = new StringBuilder();
		int keyIndex = 0;

		foreach (char c in text)
		{
			if (char.IsLetter(c))
			{
				char keyChar = key[keyIndex % key.Length];
				if (IsRussian(c))
				{
					char baseChar = char.IsUpper(c) ? 'А' : 'а';
					char baseKeyChar = IsRussian(keyChar) ? 'А' : 'A';
					int keyShift = keyChar - baseKeyChar;
					char encryptedChar = (char)((c - baseChar + keyShift) % RusAlphabetSize + baseChar);
					result.Append(encryptedChar);
				}
				else
				{
					char baseChar = char.IsUpper(c) ? 'A' : 'a';
					char baseKeyChar = IsRussian(keyChar) ? 'А' : 'A';
					int keyShift = keyChar - baseKeyChar;
					char encryptedChar = (char)((c - baseChar + keyShift) % EngAlphabetSize + baseChar);
					result.Append(encryptedChar);
				}
				keyIndex++;
			}
			else
			{
				result.Append(c);
			}
		}

		return result.ToString();
	}

	public static string Decrypt(string text, string key)
	{
		StringBuilder result = new StringBuilder();
		int keyIndex = 0;

		foreach (char c in text)
		{
			if (char.IsLetter(c))
			{
				char keyChar = key[keyIndex % key.Length];
				if (IsRussian(c))
				{
					char baseChar = char.IsUpper(c) ? 'А' : 'а';
					char baseKeyChar = IsRussian(keyChar) ? 'А' : 'A';
					int keyShift = keyChar - baseKeyChar;
					char decryptedChar = (char)((c - baseChar - keyShift + RusAlphabetSize) % RusAlphabetSize + baseChar);
					result.Append(decryptedChar);
				}
				else
				{
					char baseChar = char.IsUpper(c) ? 'A' : 'a';
					char baseKeyChar = IsRussian(keyChar) ? 'А' : 'A';
					int keyShift = keyChar - baseKeyChar;
					char decryptedChar = (char)((c - baseChar - keyShift + EngAlphabetSize) % EngAlphabetSize + baseChar);
					result.Append(decryptedChar);
				}
				keyIndex++;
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