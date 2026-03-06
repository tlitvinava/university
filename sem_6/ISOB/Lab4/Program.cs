using System.Net;

namespace Lab4;

class Program
{
	static void Main(string[] args)
	{
		var server = new TcpServer(IPAddress.Parse("127.0.0.1"), 5000);
		Console.WriteLine("Нажмите любую клавишу для завершения сервера.");
		var serverTask = Task.Run(() => server.Start());
		Console.ReadKey();
	}
}
