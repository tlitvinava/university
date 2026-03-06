namespace Server;

class Client
{
	public string IpAddress { get; }
	private readonly InMemoryServer server;

	public Client(string ipAddress, InMemoryServer server)
	{
		IpAddress = ipAddress;
		this.server = server;
		server.RegisterClient(this); // Регистрация клиента на сервере
	}

	public void SendMessage(string? message)
	{
		Console.WriteLine($"[Клиент {IpAddress}] Отправка сообщения: {message}");
		server.ProcessMessage(IpAddress, message);
	}
}
