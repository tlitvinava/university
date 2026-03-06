namespace Client;

class IpAddressServer
{
	private readonly HashSet<string> issuedIpAddresses = new HashSet<string>();
	private readonly Random random = new Random();

	public string GenerateIpAddress()
	{
		string ipAddress;
		do
		{
			int lastOctet = random.Next(0, 256); // Генерируем число от 0 до 255
			ipAddress = $"192.168.0.{lastOctet}";
		} while (issuedIpAddresses.Contains(ipAddress));

		issuedIpAddresses.Add(ipAddress);
		return ipAddress;
	}

	public void DisplayIssuedIpAddresses()
	{
		Console.WriteLine("\nСписок выданных IP-адресов:");
		foreach (var ip in issuedIpAddresses)
		{
			Console.WriteLine(ip);
		}
	}
}