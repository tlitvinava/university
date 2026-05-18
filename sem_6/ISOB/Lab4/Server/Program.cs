using System.Net;
using System.Net.Sockets;
using System.Text;

namespace Server;

class ProtectedTcpServer
{
    private readonly TcpListener server;
    private readonly Dictionary<string, ClientSession> sessions = new();
    private readonly Dictionary<string, int> failedAttempts = new();
    private readonly HashSet<string> blockedClients = new();
    private readonly object lockObj = new();
    private readonly Random random = new();
    private const int BLOCK_THRESHOLD = 3;
    private const int SEQ_WINDOW = 1000;
    private int clientCounter = 0;

    private class ClientSession
    {
        public string ClientId { get; set; } = "";
        public string IP { get; set; } = "";
        public int Port { get; set; }
        public uint ClientISN { get; set; }
        public uint ServerISN { get; set; }
        public uint LastSeq { get; set; }
        public DateTime ConnectedAt { get; set; }
    }

    public ProtectedTcpServer(IPAddress ipAddress, int port)
    {
        server = new TcpListener(ipAddress, port);
    }

    public void Start()
    {
        server.Start();
        Console.WriteLine("=== ЗАЩИЩЁННЫЙ TCP-СЕРВЕР ===");
        Console.WriteLine($"[{DateTime.Now:HH:mm:ss}] Сервер запущен на порту 5000");
        Console.WriteLine($"[{DateTime.Now:HH:mm:ss}] Режим: независимые клиенты, блокировка по ID");
        Console.WriteLine();

        try
        {
            while (true)
            {
                TcpClient client = server.AcceptTcpClient();
                var remoteEndPoint = (IPEndPoint)client.Client.RemoteEndPoint!;
                
                string clientId = $"#{++clientCounter}";
                string clientKey = $"{remoteEndPoint.Address}:{remoteEndPoint.Port}:{clientId}";

                lock (lockObj)
                {
                    if (blockedClients.Contains(clientKey))
                    {
                        Console.WriteLine($"[{DateTime.Now:HH:mm:ss}] [Клиент {clientId}] БЛОКИРОВКА: подключение отклонено");
                        client.Close();
                        continue;
                    }
                }

                Console.WriteLine($"[{DateTime.Now:HH:mm:ss}] [Клиент {clientId}] Подключение: {remoteEndPoint.Address}:{remoteEndPoint.Port}");
                HandleClient(client, remoteEndPoint, clientId, clientKey);
            }
        }
        catch (SocketException e)
        {
            Console.WriteLine($"[{DateTime.Now:HH:mm:ss}] Ошибка сервера: {e.Message}");
        }
    }

    private void HandleClient(TcpClient client, IPEndPoint remoteEndPoint, string clientId, string clientKey)
    {
        string clientIP = remoteEndPoint.Address.ToString();
        
        uint clientISN = GenerateISN();
        uint serverISN = GenerateISN();

        var session = new ClientSession
        {
            ClientId = clientId,
            IP = clientIP,
            Port = remoteEndPoint.Port,
            ClientISN = clientISN,
            ServerISN = serverISN,
            LastSeq = clientISN,
            ConnectedAt = DateTime.Now
        };

        lock (lockObj)
        {
            sessions[clientKey] = session;
        }

        try
        {
            NetworkStream stream = client.GetStream();
            byte[] buffer = new byte[1024];

            Console.WriteLine($"[{DateTime.Now:HH:mm:ss}] [Клиент {clientId}] Соединение установлено");
            Console.WriteLine($"[{DateTime.Now:HH:mm:ss}] [Клиент {clientId}] Client ISN: {clientISN}, Server ISN: {serverISN}");

            int bytesRead;
            while ((bytesRead = stream.Read(buffer, 0, buffer.Length)) != 0)
            {
                string data = Encoding.UTF8.GetString(buffer, 0, bytesRead);
                Console.WriteLine($"[{DateTime.Now:HH:mm:ss}] [Клиент {clientId}] Получено: {data}");

                if (data.StartsWith("RST:"))
                {
                    ProcessRST(data, session, clientId, clientKey, stream);
                }
                else
                {
                    session.LastSeq += (uint)data.Length;
                    byte[] response = Encoding.UTF8.GetBytes($"Эхо: {data}");
                    stream.Write(response, 0, response.Length);
                    Console.WriteLine($"[{DateTime.Now:HH:mm:ss}] [Клиент {clientId}] Отправлено: Эхо: {data}");
                }
            }
        }
        catch (Exception e)
        {
            Console.WriteLine($"[{DateTime.Now:HH:mm:ss}] [Клиент {clientId}] Разрыв: {e.Message}");
        }
        finally
        {
            lock (lockObj)
            {
                sessions.Remove(clientKey);
                failedAttempts.Remove(clientKey);
                Console.WriteLine($"[{DateTime.Now:HH:mm:ss}] [Клиент {clientId}] Соединение закрыто");
                ShowActiveClients();
            }
            client.Close();
        }
    }

    private void ProcessRST(string data, ClientSession session, string clientId, string clientKey, NetworkStream stream)
    {
        string[] parts = data.Split(':');
        if (parts.Length < 2)
        {
            Console.WriteLine($"[{DateTime.Now:HH:mm:ss}] [Клиент {clientId}] RST без seq - отклонён");
            return;
        }

        if (!uint.TryParse(parts[1], out uint rstSeq))
        {
            Console.WriteLine($"[{DateTime.Now:HH:mm:ss}] [Клиент {clientId}] RST с неверным seq - отклонён");
            return;
        }

        uint expectedSeq = session.LastSeq + 1;
        int diff = (int)(rstSeq - expectedSeq);
        bool inWindow = Math.Abs(diff) <= SEQ_WINDOW;

        Console.WriteLine($"[{DateTime.Now:HH:mm:ss}] [Клиент {clientId}] Проверка RST:");
        Console.WriteLine($"    Полученный seq: {rstSeq}");
        Console.WriteLine($"    Ожидаемый seq: {expectedSeq}");
        Console.WriteLine($"    Окно: ±{SEQ_WINDOW}");
        Console.WriteLine($"    Разница: {diff}");

        if (inWindow)
        {
            Console.WriteLine($"[{DateTime.Now:HH:mm:ss}] [Клиент {clientId}] Легитимный RST - соединение разорвано");
            
            string okMsg = "RST_OK:Легитимный RST принят";
            byte[] okData = Encoding.UTF8.GetBytes(okMsg);
            try { stream.Write(okData, 0, okData.Length); } catch { }
            
            throw new Exception("RST принят");
        }
        else
        {
            Console.WriteLine($"[{DateTime.Now:HH:mm:ss}] [Клиент {clientId}] Подозрительный RST - атака");
            HandleFailedAttempt(clientId, clientKey, stream);
        }
    }

    private void HandleFailedAttempt(string clientId, string clientKey, NetworkStream stream)
    {
        bool shouldDisconnect = false;
        
        lock (lockObj)
        {
            if (!failedAttempts.ContainsKey(clientKey))
                failedAttempts[clientKey] = 0;

            failedAttempts[clientKey]++;
            int attempts = failedAttempts[clientKey];

            Console.WriteLine($"[{DateTime.Now:HH:mm:ss}] [Клиент {clientId}] Попытка атаки! {attempts}/{BLOCK_THRESHOLD}");

            string warning = $"WARNING:Подозрительный RST! Попытка {attempts}/{BLOCK_THRESHOLD}";
            byte[] data = Encoding.UTF8.GetBytes(warning);
            stream.Write(data, 0, data.Length);

            if (attempts >= BLOCK_THRESHOLD)
            {
                blockedClients.Add(clientKey);
                failedAttempts.Remove(clientKey);
                Console.WriteLine($"[{DateTime.Now:HH:mm:ss}] [Клиент {clientId}] ЗАБЛОКИРОВАН! Превышен лимит");
                
                string blockedMsg = "BLOCKED:Вы заблокированы";
                byte[] blockedData = Encoding.UTF8.GetBytes(blockedMsg);
                stream.Write(blockedData, 0, blockedData.Length);
                
                shouldDisconnect = true;
            }
        }
        
        if (shouldDisconnect)
        {
            throw new Exception("Клиент заблокирован");
        }
    }

    private void ShowActiveClients()
    {
        Console.WriteLine($"    Активных клиентов: {sessions.Count}");
    }

    private uint GenerateISN()
    {
        long time = DateTime.UtcNow.Ticks / 10000;
        uint randomPart = (uint)(random.Next() & 0xFFFF);
        uint isn = ((uint)(time & 0xFFFFFFFF)) + randomPart;
        if (isn == 0) isn = 1;
        return isn;
    }
}

class Program
{
    static void Main(string[] args)
    {
        var server = new ProtectedTcpServer(IPAddress.Parse("127.0.0.1"), 5000);
        Console.WriteLine("Нажмите любую клавишу для завершения...");
        var serverTask = Task.Run(() => server.Start());
        Console.ReadKey();
        Console.WriteLine("\nСервер остановлен.");
    }
}
