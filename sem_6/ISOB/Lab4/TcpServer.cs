using System.Net.Sockets;
using System.Net;
using System.Text;

namespace Lab4;

class TcpServer
{
	private TcpListener server;

	public TcpServer(IPAddress ipAddress, int port)
	{
		server = new TcpListener(ipAddress, port);
	}

	public void Start()
	{
		server.Start();
		Console.WriteLine("Сервер запущен. Ожидание подключений...");

		try
		{
			while (true)
			{
				TcpClient client = server.AcceptTcpClient();
				Console.WriteLine("Подключён новый клиент!");
				HandleClient(client);
			}
		}
		catch (SocketException e)
		{
			Console.WriteLine($"Ошибка сервера: {e.Message}");
		}
		finally
		{
			server.Stop();
		}
	}

	private void HandleClient(TcpClient client)
	{
		try
		{
			NetworkStream stream = client.GetStream();
			byte[] buffer = new byte[256];
			int bytesRead;

			while ((bytesRead = stream.Read(buffer, 0, buffer.Length)) != 0)
			{
				string data = Encoding.ASCII.GetString(buffer, 0, bytesRead);
				Console.WriteLine($"Получено от клиента: {data}");

				if (data == "RST")
				{
					throw new InvalidOperationException("RST пакет обнаружен. Сервер аварийно завершает работу!");
				}

				// Эхо-ответ клиенту
				byte[] response = Encoding.ASCII.GetBytes($"Эхо: {data}");
				stream.Write(response, 0, response.Length);
			}
		}
		catch (Exception e)
		{
			Console.WriteLine($"Ошибка обработки клиента: {e.Message}");
		}
		finally
		{
			client.Close();
			Console.WriteLine("Клиент отключился.");
		}
	}
}