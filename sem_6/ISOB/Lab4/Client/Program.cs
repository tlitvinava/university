using System.Net.Sockets;
using System.Text;

namespace Client;

class Program
{
    static void Main(string[] args)
    {
        Console.WriteLine("=== КЛИЕНТ TCP-СЕРВЕРА ===");
        Console.WriteLine("Режим: тестирование защиты от RST-атак\n");

        string serverIp = "127.0.0.1";
        int serverPort = 5000;

        try
        {
            Console.WriteLine("1. Подключение к серверу...");
            var client = new TcpClient();
            client.Connect(serverIp, serverPort);
            var stream = client.GetStream();
            Console.WriteLine("   Успешно подключено!\n");

            Console.WriteLine("2. Отправка обычного сообщения...");
            string msg = "Hello Server!";
            byte[] data = Encoding.UTF8.GetBytes(msg);
            stream.Write(data, 0, data.Length);
            
            byte[] buffer = new byte[1024];
            int bytesRead = stream.Read(buffer, 0, buffer.Length);
            string response = Encoding.UTF8.GetString(buffer, 0, bytesRead);
            Console.WriteLine($"   Ответ сервера: {response}\n");

            Console.WriteLine("3. Отправка RST с неверным seq (атака)...");
            string rst = "RST:999999";
            data = Encoding.UTF8.GetBytes(rst);
            stream.Write(data, 0, data.Length);
            
            bytesRead = stream.Read(buffer, 0, buffer.Length);
            response = Encoding.UTF8.GetString(buffer, 0, bytesRead);
            Console.WriteLine($"   Ответ сервера: {response}\n");

            Thread.Sleep(500);

            Console.WriteLine("4. Отправка ещё одного RST (атака 2/3)...");
            rst = "RST:123456";
            data = Encoding.UTF8.GetBytes(rst);
            stream.Write(data, 0, data.Length);
            
            bytesRead = stream.Read(buffer, 0, buffer.Length);
            response = Encoding.UTF8.GetString(buffer, 0, bytesRead);
            Console.WriteLine($"   Ответ сервера: {response}\n");

            Thread.Sleep(500);

            Console.WriteLine("5. Отправка третьего RST (атака 3/3 - блокировка)...");
            rst = "RST:777777";
            data = Encoding.UTF8.GetBytes(rst);
            stream.Write(data, 0, data.Length);
            
            bytesRead = stream.Read(buffer, 0, buffer.Length);
            response = Encoding.UTF8.GetString(buffer, 0, bytesRead);
            Console.WriteLine($"   Ответ сервера: {response}\n");

            Console.WriteLine("6. Попытка отправить сообщение после блокировки...");
            msg = "Are you alive?";
            data = Encoding.UTF8.GetBytes(msg);
            try
            {
                stream.Write(data, 0, data.Length);
                bytesRead = stream.Read(buffer, 0, buffer.Length);
                response = Encoding.UTF8.GetString(buffer, 0, bytesRead);
                Console.WriteLine($"   Ответ: {response}");
            }
            catch (Exception)
            {
                Console.WriteLine("   Не удалось отправить - соединение закрыто сервером");
            }

            Console.WriteLine("\n=== ТЕСТИРОВАНИЕ ЗАВЕРШЕНО ===");
            Console.WriteLine("Смотрите окно сервера для просмотра логов!");

            stream.Close();
            client.Close();
        }
        catch (Exception e)
        {
            Console.WriteLine($"Ошибка: {e.Message}");
        }

        Console.WriteLine("\nНажмите Enter для выхода...");
        Console.ReadLine();
    }
}
