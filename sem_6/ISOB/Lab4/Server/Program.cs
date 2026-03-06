namespace Server;

class Program
{
	static void Main(string[] args)
	{
		var isProtected = true;
		var server = new InMemoryServer(isProtected);

		Console.Write("Запущен сервер! Текущее состояние защиты: ");
		Console.ForegroundColor = isProtected ? ConsoleColor.Green : ConsoleColor.Yellow;
		Console.WriteLine(isProtected ? "Защищён." : "Без защиты!");
		Console.ForegroundColor = ConsoleColor.Gray;

		Console.WriteLine("Меню:");
		Console.WriteLine("1 - Создать нового клиента");
		Console.WriteLine("2 - Отправить сообщение от клиента");
		Console.WriteLine("3 - Показать все сообщения на сервере");
		Console.WriteLine("4 - Выйти");

		while (true)
		{
			Console.Write("\nВыберите действие: ");
			var choice = Console.ReadLine();

			switch (choice)
			{
				case "1":
					var clientIp = server.GenerateIpAddress();

					Console.WriteLine($"[Сервер] Создан новый клиент с IP: {clientIp}");
					break;

				case "2":
					Console.Write("Введите IP адрес клиента, с которого вы хотите отправить сообщение (введите только последний байт IP): ");
					var hostAddress = Console.ReadLine();
					var ipAddress = server.EncryptIp($"192.168.0.{hostAddress}");
					var selectedClient = server.Clients.FirstOrDefault(c => c.Key == ipAddress).Value;

					if (selectedClient == null)
					{
						Console.WriteLine("Нет такого клиента.");
						break;
					}

					Console.Write($"Введите сообщение для отправки (Клиент {selectedClient.IpAddress}): ");
					var message = Console.ReadLine();
					selectedClient.SendMessage(message);
					break;

				case "3":
					server.DisplayAllMessages();
					break;

				case "4":
					Console.WriteLine("Завершение работы.");
					return;

				default:
					Console.WriteLine("[Ошибка] Неверный выбор. Попробуйте снова.");
					break;
			}
		}
	}
}
