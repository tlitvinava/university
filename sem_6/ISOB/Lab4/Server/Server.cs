using System.Security.Cryptography;
using System.Text;

namespace Server;

class InMemoryServer(bool isProtected)
{
	private readonly Dictionary<string, string?> dataStore = new();
	private readonly HashSet<string> assignedIps = new();
	private readonly Dictionary<string, Client> clients = [];
	private readonly Random random = new();
	private readonly Aes aes = Aes.Create();
	internal Dictionary<string, Client> Clients => clients;

	public string GenerateIpAddress()
	{
		string ipAddress;
		do
		{
			int lastOctet = random.Next(0, 256); // 0-255
			ipAddress = $"192.168.0.{lastOctet}";
		} while (assignedIps.Contains(ipAddress));

		assignedIps.Add(ipAddress);
		if (isProtected)
		{
			Console.WriteLine($"[DEBUG ONLY] IP адрес созданного клиента: {ipAddress}");
			ipAddress = EncryptIp(ipAddress);
		}

		_ = new Client(ipAddress, this);

		return ipAddress;
	}

	public string EncryptIp(string ipAddress)
	{
		var encryptor = aes.CreateEncryptor(aes.Key, aes.IV);
		byte[] plainBytes = Encoding.UTF8.GetBytes(ipAddress);
		byte[] encryptedBytes = encryptor.TransformFinalBlock(plainBytes, 0, plainBytes.Length);

		return Convert.ToBase64String(encryptedBytes);
	}

	public void RegisterClient(Client client)
	{
		if (!clients.ContainsKey(client.IpAddress))
		{
			clients[client.IpAddress] = client;
			Console.WriteLine($"[Клиент] Клиент с IP {client.IpAddress} зарегистрирован.");
		}
	}

	public void ProcessMessage(string clientIp, string? message)
	{
		if (message == "RST")
		{
			Console.WriteLine($"[Сервер] Обнаружено сообщение \"RST\" от клиента {clientIp}. Клиент будет удалён!");
			RemoveClient(clientIp);
		}
		else
		{
			Console.WriteLine($"[Сервер] Получено сообщение от {clientIp}: {message}");
			dataStore[clientIp] = message;
		}
	}


	private void RemoveClient(string clientIp)
	{
		if (clients.ContainsKey(clientIp))
		{
			clients.Remove(clientIp);
			assignedIps.Remove(clientIp);
			//dataStore.Remove(clientIp);
			Console.WriteLine($"[Сервер] Клиент {clientIp} удалён.");
		}
	}

	public void DisplayAllMessages()
	{
		Console.WriteLine("\n[Сервер] Сохранённые сообщения:");
		foreach (var entry in dataStore)
		{
			Console.WriteLine($"Клиент {entry.Key}: {entry.Value}");
		}
	}
}
