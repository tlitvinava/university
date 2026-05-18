using System.Net;
using System.Net.Sockets;
using System.Text;

namespace Server;

class ProtectedTcpServer
{
    private readonly TcpListener server;
    private readonly Dictionary<string, ClientSession> sessions = new();
    private readonly object lockObj = new();
    private readonly Random random = new();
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

        Console.WriteLine($"[{DateTime.Now:HH:mm:ss}] Server started on port 5000");
        Console.WriteLine($"[{DateTime.Now:HH:mm:ss}] RST attack protection: enabled");
        Console.WriteLine($"[{DateTime.Now:HH:mm:ss}] Window size: +/-{SEQ_WINDOW}");
        Console.WriteLine();

        try
        {
            while (true)
            {
                TcpClient client = server.AcceptTcpClient();
                var remoteEndPoint = (IPEndPoint)client.Client.RemoteEndPoint!;
                
                string clientId = $"#{++clientCounter}";
                string clientKey = $"{remoteEndPoint.Address}:{remoteEndPoint.Port}:{clientId}";

                Console.WriteLine($"[{DateTime.Now:HH:mm:ss}] [Server] New connection from {remoteEndPoint.Address}:{remoteEndPoint.Port}");
                HandleClient(client, remoteEndPoint, clientId, clientKey);
            }
        }
        catch (SocketException e)
        {
            Console.WriteLine($"[{DateTime.Now:HH:mm:ss}] [Server] Socket error: {e.Message}");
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
            Console.WriteLine($"[{DateTime.Now:HH:mm:ss}] [{clientId}] Connection established");
            Console.WriteLine($"[{DateTime.Now:HH:mm:ss}] [{clientId}] Client ISN: {clientISN}, Server ISN: {serverISN}");
            ShowActiveClients();
        }

        try
        {
            NetworkStream stream = client.GetStream();
            byte[] buffer = new byte[1024];

            int bytesRead;
            while ((bytesRead = stream.Read(buffer, 0, buffer.Length)) != 0)
            {
                string data = Encoding.UTF8.GetString(buffer, 0, bytesRead);
                Console.WriteLine($"[{DateTime.Now:HH:mm:ss}] [{clientId}] Received: {data}");

                if (data.StartsWith("RST:"))
                {
                    ProcessRST(data, session, clientId, stream);
                }
                else
                {
                    session.LastSeq += (uint)data.Length;
                    byte[] response = Encoding.UTF8.GetBytes($"Echo: {data}");
                    stream.Write(response, 0, response.Length);
                    Console.WriteLine($"[{DateTime.Now:HH:mm:ss}] [{clientId}] Sent: Echo: {data}");
                }
            }
        }
        catch (Exception e)
        {
            Console.WriteLine($"[{DateTime.Now:HH:mm:ss}] [{clientId}] Connection lost: {e.Message}");
        }
        finally
        {
            lock (lockObj)
            {
                sessions.Remove(clientKey);
                Console.WriteLine($"[{DateTime.Now:HH:mm:ss}] [{clientId}] Connection closed");
                ShowActiveClients();
            }
            client.Close();
        }
    }

    private void ProcessRST(string data, ClientSession session, string clientId, NetworkStream stream)
    {
        string[] parts = data.Split(':');
        if (parts.Length < 2)
        {
            Console.WriteLine($"[{DateTime.Now:HH:mm:ss}] [{clientId}] RST without seq - rejected");
            return;
        }

        if (!uint.TryParse(parts[1], out uint rstSeq))
        {
            Console.WriteLine($"[{DateTime.Now:HH:mm:ss}] [{clientId}] RST with invalid seq - rejected");
            return;
        }

        uint expectedSeq = session.LastSeq + 1;
        int diff = (int)(rstSeq - expectedSeq);
        bool inWindow = Math.Abs(diff) <= SEQ_WINDOW;

        Console.WriteLine($"[{DateTime.Now:HH:mm:ss}] [{clientId}] === RST CHECK ===");
        Console.WriteLine($"[{DateTime.Now:HH:mm:ss}] [{clientId}] Received seq: {rstSeq}");
        Console.WriteLine($"[{DateTime.Now:HH:mm:ss}] [{clientId}] Expected seq: {expectedSeq}");
        Console.WriteLine($"[{DateTime.Now:HH:mm:ss}] [{clientId}] Window: +/-{SEQ_WINDOW}");
        Console.WriteLine($"[{DateTime.Now:HH:mm:ss}] [{clientId}] Difference: {diff}");

        if (inWindow)
        {
            Console.WriteLine($"[{DateTime.Now:HH:mm:ss}] [{clientId}] Seq is within window - legitimate RST");
            Console.WriteLine($"[{DateTime.Now:HH:mm:ss}] [{clientId}] Closing connection...");
            throw new Exception("Legitimate RST - closing connection");
        }
        else
        {
            Console.WriteLine($"[{DateTime.Now:HH:mm:ss}] [{clientId}] WARNING: Suspicious RST - possible attack!");
            Console.WriteLine($"[{DateTime.Now:HH:mm:ss}] [{clientId}] Seq is outside window - attack detected!");
            Console.WriteLine($"[{DateTime.Now:HH:mm:ss}] [{clientId}] Closing malicious connection...");
            
            string response = "ATTACK_DETECTED:Suspicious RST rejected";
            byte[] responseBytes = Encoding.UTF8.GetBytes(response);
            try { stream.Write(responseBytes, 0, responseBytes.Length); } catch { }
            
            throw new Exception("Attack detected - connection closed");
        }
    }

    private void ShowActiveClients()
    {
        Console.WriteLine($"[{DateTime.Now:HH:mm:ss}] [Server] Active clients: {sessions.Count}");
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
        Console.WriteLine("Press any key to stop server...");
        
        Task.Run(() => server.Start());
        Console.ReadKey();
        
        Console.WriteLine("\n[{DateTime.Now:HH:mm:ss}] [Server] Server stopped.");
    }
}
