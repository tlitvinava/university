using System.Net.Sockets;
using System.Text;

namespace Client;

class Program
{
    static void Main(string[] args)
    {
        
        TcpClient? client = null;
        NetworkStream? stream = null;
        
        while (true)
        {
            Console.WriteLine();
            Console.WriteLine("MENU:");
            Console.WriteLine("1 - Connect to server");
            Console.WriteLine("2 - Send message");
            Console.WriteLine("3 - Send RST (attack)");
            Console.WriteLine("4 - Reconnect");
            Console.WriteLine("0 - Exit");
            Console.Write("Choose: ");

            var choice = Console.ReadLine();
            
            switch (choice)
            {
                case "1":
                    if (client != null && client.Connected)
                    {
                        Console.WriteLine("Already connected!");
                        break;
                    }
                    try
                    {
                        client = new TcpClient();
                        client.Connect("127.0.0.1", 5000);
                        stream = client.GetStream();
                        Console.WriteLine("Connected to server!");
                    }
                    catch (Exception ex)
                    {
                        Console.WriteLine($"Connection failed: {ex.Message}");
                    }
                    break;
                
                case "2":
                    if (stream == null || client == null || !client.Connected)
                    {
                        Console.WriteLine("Not connected!");
                        break;
                    }
                    Console.Write("Enter message: ");
                    var msg = Console.ReadLine();
                    if (string.IsNullOrEmpty(msg)) break;
                    
                    try
                    {
                        byte[] data = Encoding.UTF8.GetBytes(msg);
                        stream.Write(data, 0, data.Length);
                        
                        byte[] buffer = new byte[1024];
                        int bytesRead = stream.Read(buffer, 0, buffer.Length);
                        string response = Encoding.UTF8.GetString(buffer, 0, bytesRead);
                        Console.WriteLine($"Server response: {response}");
                    }
                    catch (Exception ex)
                    {
                        Console.WriteLine($"Error: {ex.Message}");
                        stream = null;
                    }
                    break;
                
                case "3":
                    if (stream == null || client == null || !client.Connected)
                    {
                        Console.WriteLine("Not connected!");
                        break;
                    }
                    Console.Write("Enter seq number (for attack test, use random like 999999): ");
                    var seqInput = Console.ReadLine();
                    if (string.IsNullOrEmpty(seqInput)) break;
                    
                    if (!uint.TryParse(seqInput, out uint seq))
                    {
                        Console.WriteLine("Invalid seq number!");
                        break;
                    }
                    
                    try
                    {
                        string rst = $"RST:{seq}";
                        byte[] data = Encoding.UTF8.GetBytes(rst);
                        stream.Write(data, 0, data.Length);
                        Console.WriteLine($"Sent RST with seq={seq}");
                        
                        byte[] buffer = new byte[1024];
                        stream.ReadTimeout = 1000;
                        try
                        {
                            int bytesRead = stream.Read(buffer, 0, buffer.Length);
                            if (bytesRead > 0)
                            {
                                string response = Encoding.UTF8.GetString(buffer, 0, bytesRead);
                                Console.WriteLine($"Server response: {response}");
                            }
                        }
                        catch (IOException)
                        {
                            Console.WriteLine("Connection closed by server (attack detected)");
                        }
                    }
                    catch (Exception ex)
                    {
                        Console.WriteLine($"Error: {ex.Message}");
                        stream = null;
                    }
                    break;
                
                case "4":
                    client?.Close();
                    client = new TcpClient();
                    try
                    {
                        client.Connect("127.0.0.1", 5000);
                        stream = client.GetStream();
                        Console.WriteLine("Reconnected!");
                    }
                    catch (Exception ex)
                    {
                        Console.WriteLine($"Reconnection failed: {ex.Message}");
                    }
                    break;
                
                case "0":
                    client?.Close();
                    Console.WriteLine("Goodbye!");
                    return;
                
                default:
                    Console.WriteLine("Invalid choice!");
                    break;
            }
        }
    }
}
